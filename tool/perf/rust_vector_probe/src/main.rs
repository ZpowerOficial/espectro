use serde_json::{json, Value};
use std::cmp::Ordering;
use std::collections::{HashMap, HashSet};
use std::env;
use std::error::Error;
use std::fs::{self, File};
use std::io::{self, Read, Seek, SeekFrom};
use std::path::{Path, PathBuf};
use std::time::Instant;

#[path = "ffi.rs"]
mod ffi;

const MAGIC: &[u8; 8] = b"ESPEPK01";
const PREFIX_LEN: u64 = 16;
const MAX_INDEX_LEN: u32 = 128 * 1024 * 1024;
const KINDS: [&str; 6] = [
    "current",
    "personality",
    "party",
    "history",
    "book",
    "country",
];
const REQUIRED_DOCUMENTS: [&str; 8] = [
    "books_catalog.json",
    "countries.json",
    "external_catalog.json",
    "historical_eras.json",
    "ideological_currents.json",
    "parties_movements.json",
    "personalities.json",
    "personalities_extended.json",
];

#[derive(Clone, Debug)]
struct Subject {
    key: String,
    kind: String,
    name: String,
    category: String,
    canonical: bool,
    coordinates: Vec<f64>,
}

#[derive(Clone, Copy, Debug)]
struct Match {
    candidate: usize,
    similarity: f64,
    shared_axes: usize,
    shared_triads: usize,
    coverage: f64,
}

#[derive(Debug)]
struct PackMetrics {
    subjects: Vec<Subject>,
    index_ms: f64,
    vector_build_ms: f64,
    rss_after_index_bytes: Option<u64>,
    rss_after_vectors_bytes: Option<u64>,
}

fn invalid(message: impl Into<String>) -> Box<dyn Error> {
    Box::new(io::Error::new(io::ErrorKind::InvalidData, message.into()))
}

fn object<'a>(
    value: &'a Value,
    path: &str,
) -> Result<&'a serde_json::Map<String, Value>, Box<dyn Error>> {
    value
        .as_object()
        .ok_or_else(|| invalid(format!("{path}: expected object")))
}

fn array<'a>(value: &'a Value, path: &str) -> Result<&'a Vec<Value>, Box<dyn Error>> {
    value
        .as_array()
        .ok_or_else(|| invalid(format!("{path}: expected array")))
}

fn string(value: &Value, path: &str) -> Result<String, Box<dyn Error>> {
    value
        .as_str()
        .map(str::to_owned)
        .ok_or_else(|| invalid(format!("{path}: expected string")))
}

fn number(value: &Value, path: &str) -> Result<f64, Box<dyn Error>> {
    let result = value
        .as_f64()
        .ok_or_else(|| invalid(format!("{path}: expected number")))?;
    if !result.is_finite() {
        return Err(invalid(format!("{path}: expected finite number")));
    }
    Ok(result)
}

fn unsigned(value: &Value, path: &str) -> Result<u64, Box<dyn Error>> {
    value
        .as_u64()
        .ok_or_else(|| invalid(format!("{path}: expected nonnegative integer")))
}

fn read_json(path: &Path) -> Result<Value, Box<dyn Error>> {
    let bytes = fs::read(path)?;
    Ok(serde_json::from_slice(&bytes)?)
}

fn count_array(root: &Value, field: &str, path: &str) -> Result<usize, Box<dyn Error>> {
    let value = root
        .get(field)
        .ok_or_else(|| invalid(format!("{path}.{field}: missing")))?;
    Ok(array(value, &format!("{path}.{field}"))?.len())
}

fn optional_question_count(data_dir: &Path, file: &str) -> Result<usize, Box<dyn Error>> {
    let path = data_dir.join(file);
    if !path.exists() {
        return Ok(0);
    }
    let root = read_json(&path)?;
    count_array(&root, "questions", file)
}

fn load_dimensions(data_dir: &Path) -> Result<(Vec<String>, Vec<String>, usize), Box<dyn Error>> {
    let axes_root = read_json(&data_dir.join("twelve_axes.json"))?;
    let triads_root = read_json(&data_dir.join("six_triangles.json"))?;
    let mut axes = Vec::new();
    for (index, raw) in array(
        axes_root
            .get("axes")
            .ok_or_else(|| invalid("twelve_axes.axes missing"))?,
        "twelve_axes.axes",
    )?
    .iter()
    .enumerate()
    {
        axes.push(string(
            object(raw, "axis")?
                .get("id")
                .ok_or_else(|| invalid("axis.id missing"))?,
            &format!("axes[{index}].id"),
        )?);
    }
    let mut triads = Vec::new();
    for (index, raw) in array(
        triads_root
            .get("categories")
            .ok_or_else(|| invalid("six_triangles.categories missing"))?,
        "six_triangles.categories",
    )?
    .iter()
    .enumerate()
    {
        let id = object(raw, "triad")?
            .get("id")
            .ok_or_else(|| invalid("triad.id missing"))?;
        let numeric = id
            .as_i64()
            .ok_or_else(|| invalid(format!("categories[{index}].id: expected integer")))?;
        triads.push(numeric.to_string());
    }
    if axes.len() != 12 || triads.len() != 6 {
        return Err(invalid(format!(
            "expected 12 axes and 6 triads, got {} and {}",
            axes.len(),
            triads.len()
        )));
    }
    ensure_unique(&axes, "axis")?;
    ensure_unique(&triads, "triad")?;

    let questions = count_array(&axes_root, "questions", "twelve_axes")?
        + count_array(&triads_root, "questions", "six_triangles")?
        + optional_question_count(data_dir, "twelve_axes_extra.json")?
        + optional_question_count(data_dir, "six_triangles_extra.json")?;
    Ok((axes, triads, questions))
}

fn ensure_unique(values: &[String], label: &str) -> Result<(), Box<dyn Error>> {
    let mut seen = HashSet::new();
    for value in values {
        if value.is_empty() || !seen.insert(value) {
            return Err(invalid(format!("empty or duplicate {label} id: {value}")));
        }
    }
    Ok(())
}

fn read_payload(
    file: &mut File,
    base: u64,
    offset: u64,
    length: u64,
) -> Result<Value, Box<dyn Error>> {
    let absolute = base
        .checked_add(offset)
        .ok_or_else(|| invalid("payload offset overflow"))?;
    file.seek(SeekFrom::Start(absolute))?;
    let size = usize::try_from(length).map_err(|_| invalid("payload too large"))?;
    let mut bytes = vec![0_u8; size];
    file.read_exact(&mut bytes)?;
    Ok(serde_json::from_slice(&bytes)?)
}

fn is_canonical_personality(id: &str, category: &str, payload: &Value) -> bool {
    let cat = category.to_lowercase();
    let subtitle = payload
        .get("subtitle")
        .and_then(Value::as_str)
        .unwrap_or("")
        .to_lowercase();
    let tier = payload
        .get("editorialBasis")
        .and_then(Value::as_object)
        .and_then(|basis| basis.get("evidenceTier"))
        .and_then(Value::as_str)
        .unwrap_or("");

    if tier == "tier2_institutional_record" || cat.contains("parlamentar") || id == "gilson_marques"
    {
        return false;
    }
    const COMMUNICATOR_IDS: [&str; 4] = [
        "raphael_lima",
        "peter_turguniev",
        "jones_manoel",
        "olavo_de_carvalho",
    ];
    if COMMUNICATOR_IDS.contains(&id)
        || cat.contains("debate público contemporâneo")
        || subtitle.contains("comunicador")
        || subtitle.contains("youtuber")
        || subtitle.contains("influenciador")
    {
        return false;
    }
    true
}

fn coordinates_for(
    kind: &str,
    key: &str,
    raw_axes: &Value,
    raw_triads: &Value,
    axis_ids: &[String],
    triad_ids: &[String],
) -> Result<Vec<f64>, Box<dyn Error>> {
    let axes_object = object(raw_axes, &format!("{key}.axes"))?;
    let triads_object = object(raw_triads, &format!("{key}.triangles"))?;
    let mut coordinates = vec![f64::NAN; axis_ids.len() + triad_ids.len() * 3];

    for (index, id) in axis_ids.iter().enumerate() {
        let Some(raw) = axes_object.get(id) else {
            continue;
        };
        if kind == "current" {
            let profile = object(raw, &format!("{key}.axes.{id}"))?;
            let mu = number(
                profile
                    .get("mu")
                    .ok_or_else(|| invalid("current axis mu missing"))?,
                "current axis mu",
            )?;
            let relevance = number(
                profile
                    .get("relevance")
                    .ok_or_else(|| invalid("current axis relevance missing"))?,
                "current axis relevance",
            )?;
            if !(-1.0..=1.0).contains(&mu) || !(0.0..=1.0).contains(&relevance) {
                return Err(invalid(format!("invalid current axis profile: {key}.{id}")));
            }
            if relevance > 0.0 {
                coordinates[index] = mu;
            }
        } else {
            let value = number(raw, &format!("{key}.axes.{id}"))?;
            if !(-1.0..=1.0).contains(&value) {
                return Err(invalid(format!("invalid atlas axis value: {key}.{id}")));
            }
            coordinates[index] = value;
        }
    }

    for (index, id) in triad_ids.iter().enumerate() {
        let Some(raw) = triads_object.get(id) else {
            continue;
        };
        let (raw_mu, relevance, tolerance) = if kind == "current" {
            let profile = object(raw, &format!("{key}.triangles.{id}"))?;
            let relevance = number(
                profile
                    .get("relevance")
                    .ok_or_else(|| invalid("current triad relevance missing"))?,
                "current triad relevance",
            )?;
            if !(0.0..=1.0).contains(&relevance) {
                return Err(invalid(format!(
                    "invalid current triad relevance: {key}.{id}"
                )));
            }
            (
                profile
                    .get("mu")
                    .ok_or_else(|| invalid("current triad mu missing"))?,
                relevance,
                0.01,
            )
        } else {
            (raw, 1.0, 0.015)
        };
        let values = array(raw_mu, &format!("{key}.triangles.{id}"))?;
        if values.len() != 3 {
            return Err(invalid(format!(
                "{key}.triangles.{id}: expected three coordinates"
            )));
        }
        let a = number(&values[0], "triad[0]")?;
        let b = number(&values[1], "triad[1]")?;
        let c = number(&values[2], "triad[2]")?;
        let sum = a + b + c;
        if a < 0.0 || b < 0.0 || c < 0.0 || (sum - 1.0).abs() > tolerance {
            return Err(invalid(format!(
                "invalid triad composition: {key}.{id} sum={sum}"
            )));
        }
        if kind != "current" || relevance > 0.0 {
            let offset = axis_ids.len() + index * 3;
            coordinates[offset] = a / sum;
            coordinates[offset + 1] = b / sum;
            coordinates[offset + 2] = c / sum;
        }
    }
    Ok(coordinates)
}

fn load_pack(
    path: &Path,
    axis_ids: &[String],
    triad_ids: &[String],
) -> Result<PackMetrics, Box<dyn Error>> {
    let mut file = File::open(path)?;
    let file_len = file.metadata()?.len();
    let index_started = Instant::now();
    let mut prefix = [0_u8; 16];
    file.read_exact(&mut prefix)?;
    if &prefix[0..8] != MAGIC {
        return Err(invalid("invalid EPACK magic"));
    }
    let index_len = u32::from_le_bytes(prefix[8..12].try_into().unwrap());
    if prefix[12..16] != [0, 0, 0, 0] || index_len == 0 || index_len > MAX_INDEX_LEN {
        return Err(invalid("invalid EPACK index length"));
    }
    if PREFIX_LEN + u64::from(index_len) > file_len {
        return Err(invalid("truncated EPACK index"));
    }
    let mut index_bytes = vec![0_u8; index_len as usize];
    file.read_exact(&mut index_bytes)?;
    let index: Value = serde_json::from_slice(&index_bytes)?;
    drop(index_bytes);
    let index_ms = index_started.elapsed().as_secs_f64() * 1000.0;
    let rss_after_index_bytes = current_rss_bytes();

    let documents = object(
        index
            .get("documents")
            .ok_or_else(|| invalid("EPACK documents missing"))?,
        "documents",
    )?;
    for required in REQUIRED_DOCUMENTS {
        if !documents.contains_key(required) {
            return Err(invalid(format!("missing EPACK document: {required}")));
        }
    }
    let rows = array(
        index
            .get("rows")
            .ok_or_else(|| invalid("EPACK rows missing"))?,
        "rows",
    )?;
    let base = PREFIX_LEN + u64::from(index_len);
    let vector_started = Instant::now();
    let mut subjects = Vec::with_capacity(rows.len());
    let mut keys = HashSet::with_capacity(rows.len());
    let mut ordinals: HashMap<(String, String), u64> = HashMap::new();
    let mut next_offset = 0_u64;

    for (row_number, raw_row) in rows.iter().enumerate() {
        let fields = array(raw_row, "EPACK row")?;
        if fields.len() != 11 {
            return Err(invalid(format!("row {row_number}: expected 11 fields")));
        }
        let path_name = string(&fields[0], "row.path")?;
        let slot = string(&fields[1], "row.slot")?;
        let ordinal = unsigned(&fields[2], "row.ordinal")?;
        let kind = string(&fields[3], "row.kind")?;
        let id = string(&fields[4], "row.id")?;
        let name = string(&fields[5], "row.name")?;
        let category = string(&fields[6], "row.category")?;
        let raw_axes = &fields[7];
        let raw_triads = &fields[8];
        object(raw_axes, "row.axes")?;
        object(raw_triads, "row.triangles")?;
        let offset = unsigned(&fields[9], "row.offset")?;
        let length = unsigned(&fields[10], "row.length")?;
        let ordinal_key = (path_name.clone(), slot);
        let expected_ordinal = ordinals.get(&ordinal_key).copied().unwrap_or(0);
        if ordinal != expected_ordinal {
            return Err(invalid(format!("row {row_number}: invalid ordinal")));
        }
        ordinals.insert(ordinal_key, expected_ordinal + 1);
        if offset != next_offset
            || length == 0
            || base
                .checked_add(offset)
                .and_then(|v| v.checked_add(length))
                .map_or(true, |end| end > file_len)
        {
            return Err(invalid(format!("row {row_number}: invalid payload range")));
        }
        next_offset = next_offset
            .checked_add(length)
            .ok_or_else(|| invalid("EPACK payload size overflow"))?;
        if !documents.contains_key(&path_name) {
            return Err(invalid(format!(
                "row {row_number}: unknown document {path_name}"
            )));
        }
        if !matches!(
            kind.as_str(),
            "current" | "personality" | "party" | "history" | "book" | "country"
        ) {
            return Err(invalid(format!("unsupported EPACK kind: {kind}")));
        }
        let key = format!("{kind}:{id}");
        if !keys.insert(key.clone()) {
            return Err(invalid(format!("duplicate EPACK key: {key}")));
        }

        let canonical = if kind == "personality" {
            let payload = read_payload(&mut file, base, offset, length)?;
            let family_key = if kind == "current" {
                "family"
            } else {
                "category"
            };
            if payload.get("id").and_then(Value::as_str) != Some(id.as_str())
                || payload.get("name").and_then(Value::as_str) != Some(name.as_str())
                || payload.get(family_key).and_then(Value::as_str) != Some(category.as_str())
                || payload.get("axes") != Some(raw_axes)
                || payload.get("triangles") != Some(raw_triads)
            {
                return Err(invalid(format!("EPACK index/payload mismatch: {key}")));
            }
            is_canonical_personality(&id, &category, &payload)
        } else {
            true
        };
        let coordinates = coordinates_for(&kind, &key, raw_axes, raw_triads, axis_ids, triad_ids)?;
        subjects.push(Subject {
            key,
            kind,
            name,
            category,
            canonical,
            coordinates,
        });
    }
    if base.checked_add(next_offset) != Some(file_len) {
        return Err(invalid("unexpected EPACK payload length"));
    }
    if subjects.len() != 2906 {
        return Err(invalid(format!(
            "expected 2906 profiles, found {}",
            subjects.len()
        )));
    }
    drop(index);
    let vector_build_ms = vector_started.elapsed().as_secs_f64() * 1000.0;
    let rss_after_vectors_bytes = current_rss_bytes();
    Ok(PackMetrics {
        subjects,
        index_ms,
        vector_build_ms,
        rss_after_index_bytes,
        rss_after_vectors_bytes,
    })
}

fn valid_axis(value: f64) -> bool {
    value.is_finite() && (-1.0..=1.0).contains(&value)
}

fn valid_composition(a: f64, b: f64, c: f64) -> bool {
    a.is_finite()
        && b.is_finite()
        && c.is_finite()
        && (0.0..=1.0).contains(&a)
        && (0.0..=1.0).contains(&b)
        && (0.0..=1.0).contains(&c)
        && ((a + b + c) - 1.0).abs() < 1e-6
}

fn compare(a: &Subject, b: &Subject, axis_count: usize, triad_count: usize) -> Option<Match> {
    let mut shared_axes = 0_usize;
    let mut shared_triads = 0_usize;
    let mut union_axes = 0_usize;
    let mut union_triads = 0_usize;
    let mut sum_squared = 0.0_f64;

    for index in 0..axis_count {
        let av = a.coordinates[index];
        let bv = b.coordinates[index];
        let valid_a = valid_axis(av);
        let valid_b = valid_axis(bv);
        if valid_a || valid_b {
            union_axes += 1;
        }
        if !valid_a || !valid_b {
            continue;
        }
        shared_axes += 1;
        let distance = ((av - bv).abs() / 2.0).clamp(0.0, 1.0);
        sum_squared += distance * distance;
    }

    for index in 0..triad_count {
        let offset = axis_count + index * 3;
        let a0 = a.coordinates[offset];
        let a1 = a.coordinates[offset + 1];
        let a2 = a.coordinates[offset + 2];
        let b0 = b.coordinates[offset];
        let b1 = b.coordinates[offset + 1];
        let b2 = b.coordinates[offset + 2];
        let valid_a = valid_composition(a0, a1, a2);
        let valid_b = valid_composition(b0, b1, b2);
        if valid_a || valid_b {
            union_triads += 1;
        }
        if !valid_a || !valid_b {
            continue;
        }
        shared_triads += 1;
        let d0 = a0 - b0;
        let d1 = a1 - b1;
        let d2 = a2 - b2;
        let squared = d0 * d0 + d1 * d1 + d2 * d2;
        let distance = (squared / 2.0).sqrt().clamp(0.0, 1.0);
        sum_squared += distance * distance;
    }

    let shared_count = shared_axes + shared_triads;
    if shared_count == 0 {
        return None;
    }
    let union_count = union_axes + union_triads;
    let mean_squared = sum_squared / shared_count as f64;
    let similarity = ((1.0 - mean_squared.sqrt()) * 100.0).clamp(0.0, 100.0);
    let coverage = shared_count as f64 / union_count as f64;
    Some(Match {
        candidate: 0,
        similarity,
        shared_axes,
        shared_triads,
        coverage,
    })
}

fn rank_for(
    subject_index: usize,
    subjects: &[Subject],
    axis_count: usize,
    triad_count: usize,
) -> Vec<Match> {
    let subject = &subjects[subject_index];
    let mut matches = Vec::new();
    for (candidate_index, candidate) in subjects.iter().enumerate() {
        if candidate.key == subject.key {
            continue;
        }
        if subject.canonical && !candidate.canonical {
            continue;
        }
        if let Some(mut found) = compare(subject, candidate, axis_count, triad_count) {
            if found.shared_axes + found.shared_triads >= 8 && found.coverage >= 0.6 {
                found.candidate = candidate_index;
                matches.push(found);
            }
        }
    }
    matches.sort_by(|left, right| {
        right
            .similarity
            .partial_cmp(&left.similarity)
            .unwrap_or(Ordering::Equal)
            .then_with(|| {
                subjects[left.candidate]
                    .key
                    .cmp(&subjects[right.candidate].key)
            })
    });
    matches
}

fn selected_profile_keys(subjects: &[Subject]) -> Result<Vec<String>, Box<dyn Error>> {
    let mut selected = Vec::new();
    for kind in KINDS {
        let mut candidates: Vec<&str> = subjects
            .iter()
            .filter(|subject| subject.key.starts_with(&format!("{kind}:")))
            .map(|subject| subject.key.as_str())
            .collect();
        candidates.sort_unstable();
        selected.extend(candidates.into_iter().take(2).map(str::to_owned));
    }
    if selected.len() != 12 {
        return Err(invalid(format!(
            "expected 12 selected profiles, got {}",
            selected.len()
        )));
    }
    Ok(selected)
}

fn build_vector_snapshot(
    subjects: &[Subject],
    axis_count: usize,
    triad_count: usize,
) -> Result<String, Box<dyn Error>> {
    let mut output = String::new();
    let mut sorted: Vec<&Subject> = subjects.iter().collect();
    sorted.sort_by(|a, b| a.key.cmp(&b.key));
    for subject in sorted {
        let mut row = vec![
            json!(subject.key),
            json!(subject.kind),
            json!(subject.name),
            json!(subject.category),
            json!(subject.canonical),
        ];
        for index in 0..axis_count {
            let value = subject.coordinates[index];
            row.push(if value.is_finite() {
                json!(value)
            } else {
                Value::Null
            });
        }
        for index in 0..triad_count {
            let offset = axis_count + index * 3;
            let a = subject.coordinates[offset];
            let b = subject.coordinates[offset + 1];
            let c = subject.coordinates[offset + 2];
            row.push(if a.is_finite() && b.is_finite() && c.is_finite() {
                json!([a, b, c])
            } else {
                Value::Null
            });
        }
        output.push_str(&serde_json::to_string(&Value::Array(row))?);
        output.push('\n');
    }
    Ok(output)
}

fn build_ranking_snapshot(
    subjects: &[Subject],
    axis_count: usize,
    triad_count: usize,
) -> Result<(String, usize), Box<dyn Error>> {
    let selected = selected_profile_keys(subjects)?;
    let by_key: HashMap<&str, usize> = subjects
        .iter()
        .enumerate()
        .map(|(index, subject)| (subject.key.as_str(), index))
        .collect();
    let mut output = String::new();
    let mut ranking_lines = 0_usize;
    for query_key in selected {
        let query_index = *by_key
            .get(query_key.as_str())
            .ok_or_else(|| invalid(format!("selected profile missing: {query_key}")))?;
        let matches = rank_for(query_index, subjects, axis_count, triad_count);
        for (rank, found) in matches.iter().enumerate() {
            let candidate = &subjects[found.candidate];
            let row = json!([
                query_key,
                rank,
                candidate.key,
                found.similarity,
                found.shared_axes,
                found.shared_triads,
                found.coverage,
            ]);
            output.push_str(&serde_json::to_string(&row)?);
            output.push('\n');
            ranking_lines += 1;
        }
    }
    Ok((output, ranking_lines))
}

fn write_snapshot_files(
    out_dir: &Path,
    vectors: &str,
    rankings: &str,
) -> Result<(), Box<dyn Error>> {
    fs::create_dir_all(out_dir)?;
    fs::write(out_dir.join("rust_vectors.jsonl"), vectors)?;
    fs::write(out_dir.join("rust_rankings.jsonl"), rankings)?;
    Ok(())
}

fn current_rss_bytes() -> Option<u64> {
    let status = fs::read_to_string("/proc/self/status").ok()?;
    for line in status.lines() {
        if let Some(value) = line.strip_prefix("VmRSS:") {
            let kib = value.split_whitespace().next()?.parse::<u64>().ok()?;
            return Some(kib * 1024);
        }
    }
    None
}

fn run() -> Result<(), Box<dyn Error>> {
    let args: Vec<String> = env::args().collect();
    if args.len() != 4 {
        return Err(invalid(
            "usage: epack_rust_probe <catalog.epack> <assets/data> <output-dir>",
        ));
    }
    let pack_path = PathBuf::from(&args[1]);
    let data_dir = PathBuf::from(&args[2]);
    let out_dir = PathBuf::from(&args[3]);
    let total_started = Instant::now();
    let rss_before_bytes = current_rss_bytes();

    let metadata_started = Instant::now();
    let (axis_ids, triad_ids, questions) = load_dimensions(&data_dir)?;
    let metadata_load_ms = metadata_started.elapsed().as_secs_f64() * 1000.0;
    if questions != 1104 {
        return Err(invalid(format!(
            "expected 1104 questions, found {questions}"
        )));
    }

    let pack = load_pack(&pack_path, &axis_ids, &triad_ids)?;
    let subject_count = pack.subjects.len();
    let vector_snapshot = build_vector_snapshot(&pack.subjects, axis_ids.len(), triad_ids.len())?;
    let ranking_started = Instant::now();
    let (ranking_snapshot, ranking_lines) =
        build_ranking_snapshot(&pack.subjects, axis_ids.len(), triad_ids.len())?;
    let ranking_ms = ranking_started.elapsed().as_secs_f64() * 1000.0;
    let rss_after_ranking_bytes = current_rss_bytes();
    write_snapshot_files(&out_dir, &vector_snapshot, &ranking_snapshot)?;
    let total_ms = total_started.elapsed().as_secs_f64() * 1000.0;
    let current_count = pack
        .subjects
        .iter()
        .filter(|subject| subject.kind == "current")
        .count();
    let atlas_count = subject_count - current_count;
    if current_count != 289 || atlas_count != 2617 || ranking_lines != 19350 {
        return Err(invalid(format!("unexpected counts: currents={current_count}, atlas={atlas_count}, ranking_lines={ranking_lines}")));
    }

    let catalog_ready_ms = pack.index_ms + pack.vector_build_ms;
    let result = json!({
        "questions": questions,
        "currents": current_count,
        "atlas_entries": atlas_count,
        "subjects": subject_count,
        "selected_profiles": 12,
        "index_ms": pack.index_ms,
        "vector_build_ms": pack.vector_build_ms,
        "catalog_ready_ms": catalog_ready_ms,
        "ranking_ms": ranking_ms,
        "metadata_load_ms": metadata_load_ms,
        "total_ms": total_ms,
        "rss_before_bytes": rss_before_bytes,
        "rss_after_index_bytes": pack.rss_after_index_bytes,
        "rss_after_vectors_bytes": pack.rss_after_vectors_bytes,
        "rss_after_ranking_bytes": rss_after_ranking_bytes,
    });
    println!("EP6A RESULT {}", serde_json::to_string(&result)?);
    Ok(())
}

fn main() {
    if let Err(error) = run() {
        eprintln!("EP6A ERROR {error}");
        std::process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn complete_coordinates() -> Vec<f64> {
        let mut coordinates = vec![0.0; 30];
        for triad in 0..6 {
            coordinates[12 + triad * 3] = 1.0;
        }
        coordinates
    }

    fn subject(key: &str, canonical: bool, coordinates: Vec<f64>) -> Subject {
        Subject {
            key: key.to_owned(),
            kind: "personality".to_owned(),
            name: key.to_owned(),
            category: "test".to_owned(),
            canonical,
            coordinates,
        }
    }

    #[test]
    fn identical_profiles_have_full_similarity() {
        let coordinates = complete_coordinates();
        let a = subject("personality:a", true, coordinates.clone());
        let b = subject("personality:b", true, coordinates);
        let found = compare(&a, &b, 12, 6).unwrap();
        assert_eq!(found.similarity, 100.0);
        assert_eq!(found.shared_axes, 12);
        assert_eq!(found.shared_triads, 6);
        assert_eq!(found.coverage, 1.0);
    }

    #[test]
    fn missing_dimensions_are_excluded_from_intersection_and_union() {
        let mut a_values = vec![f64::NAN; 30];
        let mut b_values = vec![f64::NAN; 30];
        for index in 0..8 {
            a_values[index] = 0.0;
            b_values[index] = 0.5;
        }
        let a = subject("personality:a", true, a_values);
        let b = subject("personality:b", true, b_values);
        let found = compare(&a, &b, 12, 6).unwrap();
        assert_eq!(found.shared_axes, 8);
        assert_eq!(found.coverage, 1.0);
        assert!((found.similarity - 75.0).abs() < 1e-12);
    }

    #[test]
    fn ranking_requires_eight_shared_dimensions() {
        let mut a_values = vec![f64::NAN; 30];
        let mut b_values = vec![f64::NAN; 30];
        for index in 0..7 {
            a_values[index] = 0.0;
            b_values[index] = 0.0;
        }
        let subjects = vec![
            subject("personality:a", true, a_values),
            subject("personality:b", true, b_values),
        ];
        assert!(rank_for(0, &subjects, 12, 6).is_empty());
    }

    #[test]
    fn ranking_breaks_equal_scores_by_key() {
        let coordinates = complete_coordinates();
        let subjects = vec![
            subject("personality:query", true, coordinates.clone()),
            subject("personality:z", true, coordinates.clone()),
            subject("personality:a", true, coordinates),
        ];
        let ranked = rank_for(0, &subjects, 12, 6);
        assert_eq!(ranked.len(), 2);
        assert_eq!(subjects[ranked[0].candidate].key, "personality:a");
        assert_eq!(subjects[ranked[1].candidate].key, "personality:z");
    }

    #[test]
    fn canonical_query_excludes_noncanonical_candidates() {
        let coordinates = complete_coordinates();
        let subjects = vec![
            subject("personality:query", true, coordinates.clone()),
            subject("personality:canonical", true, coordinates.clone()),
            subject("personality:communicator", false, coordinates),
        ];
        let ranked = rank_for(0, &subjects, 12, 6);
        assert_eq!(ranked.len(), 1);
        assert_eq!(subjects[ranked[0].candidate].key, "personality:canonical");
    }
}
