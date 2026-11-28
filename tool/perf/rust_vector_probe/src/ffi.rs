use super::*;
use std::cell::RefCell;
use std::ffi::{CStr, CString};
use std::os::raw::c_char;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::path::Path;
use std::ptr;
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering};

static LIVE_HANDLES: AtomicUsize = AtomicUsize::new(0);
static HANDLES_OPENED: AtomicU64 = AtomicU64::new(0);
static HANDLES_FREED: AtomicU64 = AtomicU64::new(0);

thread_local! {
    static LAST_ERROR: RefCell<CString> = RefCell::new(CString::new("").expect("empty CString"));
}

pub struct EngineHandle {
    subjects: Vec<Subject>,
    axis_count: usize,
    triad_count: usize,
    // NUL-terminated keys in one immutable allocation. Pointers returned by
    // subject_key_at remain valid until the handle is freed.
    subject_key_blob: Vec<u8>,
    subject_key_offsets: Vec<usize>,
    // Only handles created by the public open function participate in counters.
    tracked: bool,
}

fn set_last_error(message: &str) {
    let safe = message.replace('\0', " ");
    let value = CString::new(safe).unwrap_or_else(|_| CString::new("unknown FFI error").unwrap());
    LAST_ERROR.with(|slot| *slot.borrow_mut() = value);
}

unsafe fn c_string(value: *const c_char, label: &str) -> Result<String, String> {
    if value.is_null() {
        return Err(format!("{label} pointer is null"));
    }
    let text = unsafe { CStr::from_ptr(value) };
    text.to_str()
        .map(str::to_owned)
        .map_err(|error| format!("{label} is not UTF-8: {error}"))
}

#[no_mangle]
pub extern "C" fn espectro_engine_abi_version() -> u32 {
    2
}

/// Number of live handles created through espectro_engine_open.
#[no_mangle]
pub extern "C" fn espectro_engine_live_handles() -> u64 {
    LIVE_HANDLES.load(Ordering::Relaxed) as u64
}

/// Monotonic count of successful calls to espectro_engine_open.
#[no_mangle]
pub extern "C" fn espectro_engine_total_handles_opened() -> u64 {
    HANDLES_OPENED.load(Ordering::Relaxed)
}

/// Monotonic count of tracked handles released through espectro_engine_free.
#[no_mangle]
pub extern "C" fn espectro_engine_total_handles_freed() -> u64 {
    HANDLES_FREED.load(Ordering::Relaxed)
}

#[no_mangle]
pub extern "C" fn espectro_engine_last_error() -> *const c_char {
    LAST_ERROR.with(|slot| slot.borrow().as_ptr())
}

/// Opens an EPACK file and builds the compact vector index. The data directory
/// supplies the canonical 12-axis and 6-triad definitions used by the app.
#[no_mangle]
pub unsafe extern "C" fn espectro_engine_open(
    pack_path: *const c_char,
    data_dir: *const c_char,
) -> *mut EngineHandle {
    let outcome = catch_unwind(AssertUnwindSafe(|| -> Result<EngineHandle, String> {
        let pack_path = unsafe { c_string(pack_path, "pack_path") }?;
        let data_dir = unsafe { c_string(data_dir, "data_dir") }?;
        let (axis_ids, triad_ids, questions) =
            load_dimensions(Path::new(&data_dir)).map_err(|error| error.to_string())?;
        if questions != 1104 {
            return Err(format!("expected 1104 questions, found {questions}"));
        }
        let pack = load_pack(Path::new(&pack_path), &axis_ids, &triad_ids)
            .map_err(|error| error.to_string())?;
        let current_count = pack
            .subjects
            .iter()
            .filter(|subject| subject.kind == "current")
            .count();
        let atlas_count = pack.subjects.len().saturating_sub(current_count);
        if pack.subjects.len() != 2906 || current_count != 289 || atlas_count != 2617 {
            return Err(format!(
                "unexpected catalog counts: subjects={}, currents={current_count}, atlas={atlas_count}",
                pack.subjects.len()
            ));
        }
        let mut subject_key_blob = Vec::new();
        let mut subject_key_offsets = Vec::with_capacity(pack.subjects.len());
        for subject in &pack.subjects {
            if subject.key.as_bytes().contains(&0) {
                return Err(format!("subject key contains NUL: {}", subject.key));
            }
            subject_key_offsets.push(subject_key_blob.len());
            subject_key_blob.extend_from_slice(subject.key.as_bytes());
            subject_key_blob.push(0);
        }
        Ok(EngineHandle {
            subjects: pack.subjects,
            axis_count: axis_ids.len(),
            triad_count: triad_ids.len(),
            subject_key_blob,
            subject_key_offsets,
            tracked: true,
        })
    }));

    match outcome {
        Ok(Ok(handle)) => {
            let raw = Box::into_raw(Box::new(handle));
            LIVE_HANDLES.fetch_add(1, Ordering::Relaxed);
            HANDLES_OPENED.fetch_add(1, Ordering::Relaxed);
            set_last_error("");
            raw
        }
        Ok(Err(error)) => {
            set_last_error(&error);
            ptr::null_mut()
        }
        Err(_) => {
            set_last_error("panic while opening EPACK engine");
            ptr::null_mut()
        }
    }
}

#[no_mangle]
pub unsafe extern "C" fn espectro_engine_subject_count(handle: *const EngineHandle) -> usize {
    unsafe { handle.as_ref() }.map_or(0, |engine| engine.subjects.len())
}

/// Returns a borrowed NUL-terminated subject key. The pointer remains valid
/// until espectro_engine_free(handle) and must not be freed by the caller.
#[no_mangle]
pub unsafe extern "C" fn espectro_engine_subject_key_at(
    handle: *const EngineHandle,
    index: usize,
) -> *const c_char {
    let Some(engine) = (unsafe { handle.as_ref() }) else {
        set_last_error("engine handle is null");
        return ptr::null();
    };
    let Some(offset) = engine.subject_key_offsets.get(index) else {
        set_last_error("subject index out of range");
        return ptr::null();
    };
    set_last_error("");
    // The blob is immutable after EngineHandle construction and contains a
    // NUL terminator after every UTF-8 key.
    unsafe {
        engine
            .subject_key_blob
            .as_ptr()
            .add(*offset)
            .cast::<c_char>()
    }
}

/// Returns JSON rows [rank, key, similarity, sharedAxes, sharedTriads, coverage].
/// A limit of zero requests the complete ranking.
#[no_mangle]
pub unsafe extern "C" fn espectro_engine_rank_json(
    handle: *const EngineHandle,
    query_key: *const c_char,
    limit: usize,
) -> *mut c_char {
    let outcome = catch_unwind(AssertUnwindSafe(|| -> Result<CString, String> {
        let engine =
            unsafe { handle.as_ref() }.ok_or_else(|| "engine handle is null".to_owned())?;
        let query_key = unsafe { c_string(query_key, "query_key") }?;
        let query_index = engine
            .subjects
            .iter()
            .position(|subject| subject.key == query_key)
            .ok_or_else(|| format!("unknown query subject: {query_key}"))?;
        let matches = rank_for(
            query_index,
            &engine.subjects,
            engine.axis_count,
            engine.triad_count,
        );
        let count = if limit == 0 {
            matches.len()
        } else {
            limit.min(matches.len())
        };
        let rows: Vec<Value> = matches
            .iter()
            .take(count)
            .enumerate()
            .map(|(rank, found)| {
                let candidate = &engine.subjects[found.candidate];
                json!([
                    rank,
                    candidate.key,
                    found.similarity,
                    found.shared_axes,
                    found.shared_triads,
                    found.coverage
                ])
            })
            .collect();
        let encoded = serde_json::to_string(&rows).map_err(|error| error.to_string())?;
        CString::new(encoded).map_err(|error| error.to_string())
    }));

    match outcome {
        Ok(Ok(value)) => {
            set_last_error("");
            value.into_raw()
        }
        Ok(Err(error)) => {
            set_last_error(&error);
            ptr::null_mut()
        }
        Err(_) => {
            set_last_error("panic while ranking EPACK subjects");
            ptr::null_mut()
        }
    }
}

/// Writes ranking rows into caller-owned f64 storage. Each row has five
/// values: candidate_index, similarity, shared_axes, shared_triads, coverage.
/// `capacity` is measured in rows. Returns the row count, or -1 on error.
/// A limit of zero requests the complete ranking.
#[no_mangle]
pub unsafe extern "C" fn espectro_engine_rank_f64(
    handle: *const EngineHandle,
    query_key: *const c_char,
    limit: usize,
    output: *mut f64,
    capacity: usize,
) -> isize {
    let outcome = catch_unwind(AssertUnwindSafe(|| -> Result<isize, String> {
        let engine =
            unsafe { handle.as_ref() }.ok_or_else(|| "engine handle is null".to_owned())?;
        let query_key = unsafe { c_string(query_key, "query_key") }?;
        let query_index = engine
            .subjects
            .iter()
            .position(|subject| subject.key == query_key)
            .ok_or_else(|| format!("unknown query subject: {query_key}"))?;
        let matches = rank_for(
            query_index,
            &engine.subjects,
            engine.axis_count,
            engine.triad_count,
        );
        let count = if limit == 0 {
            matches.len()
        } else {
            limit.min(matches.len())
        };
        if count > capacity {
            return Err(format!(
                "output capacity too small: need {count} rows, have {capacity}"
            ));
        }
        let value_count = count
            .checked_mul(5)
            .ok_or_else(|| "binary output size overflow".to_owned())?;
        if value_count > 0 && output.is_null() {
            return Err("binary output pointer is null".to_owned());
        }
        if value_count > 0 {
            let values = unsafe { std::slice::from_raw_parts_mut(output, value_count) };
            for (row_index, found) in matches.iter().take(count).enumerate() {
                let base = row_index * 5;
                values[base] = found.candidate as f64;
                values[base + 1] = found.similarity;
                values[base + 2] = found.shared_axes as f64;
                values[base + 3] = found.shared_triads as f64;
                values[base + 4] = found.coverage;
            }
        }
        isize::try_from(count).map_err(|_| "ranking row count exceeds isize".to_owned())
    }));

    match outcome {
        Ok(Ok(count)) => {
            set_last_error("");
            count
        }
        Ok(Err(error)) => {
            set_last_error(&error);
            -1
        }
        Err(_) => {
            set_last_error("panic while writing binary EPACK ranking");
            -1
        }
    }
}

#[no_mangle]
pub unsafe extern "C" fn espectro_string_free(value: *mut c_char) {
    if !value.is_null() {
        unsafe { drop(CString::from_raw(value)) };
    }
}

#[no_mangle]
pub unsafe extern "C" fn espectro_engine_free(handle: *mut EngineHandle) {
    if !handle.is_null() {
        let owned = unsafe { Box::from_raw(handle) };
        let tracked = owned.tracked;
        drop(owned);
        if tracked {
            let previous = LIVE_HANDLES.fetch_sub(1, Ordering::Relaxed);
            debug_assert!(previous > 0, "tracked handle counter underflow");
            HANDLES_FREED.fetch_add(1, Ordering::Relaxed);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn test_engine() -> EngineHandle {
        let mut coordinates = vec![0.0; 30];
        for triad in 0..6 {
            coordinates[12 + triad * 3] = 1.0;
        }
        let make_subject = |key: &str| Subject {
            key: key.to_owned(),
            kind: "personality".to_owned(),
            name: key.to_owned(),
            category: "test".to_owned(),
            canonical: true,
            coordinates: coordinates.clone(),
        };
        let subjects = vec![
            make_subject("personality:query"),
            make_subject("personality:candidate"),
        ];
        let mut subject_key_blob = Vec::new();
        let mut subject_key_offsets = Vec::new();
        for subject in &subjects {
            subject_key_offsets.push(subject_key_blob.len());
            subject_key_blob.extend_from_slice(subject.key.as_bytes());
            subject_key_blob.push(0);
        }
        EngineHandle {
            subjects,
            axis_count: 12,
            triad_count: 6,
            subject_key_blob,
            subject_key_offsets,
            tracked: false,
        }
    }

    #[test]
    fn tracked_handle_counters_return_to_baseline() {
        let live_before = LIVE_HANDLES.load(Ordering::Relaxed);
        let opened_before = HANDLES_OPENED.load(Ordering::Relaxed);
        let freed_before = HANDLES_FREED.load(Ordering::Relaxed);
        let mut handle = test_engine();
        handle.tracked = true;
        LIVE_HANDLES.fetch_add(1, Ordering::Relaxed);
        HANDLES_OPENED.fetch_add(1, Ordering::Relaxed);
        let raw = Box::into_raw(Box::new(handle));

        assert_eq!(LIVE_HANDLES.load(Ordering::Relaxed), live_before + 1);
        unsafe { espectro_engine_free(raw) };
        assert_eq!(LIVE_HANDLES.load(Ordering::Relaxed), live_before);
        assert_eq!(HANDLES_OPENED.load(Ordering::Relaxed), opened_before + 1);
        assert_eq!(HANDLES_FREED.load(Ordering::Relaxed), freed_before + 1);
    }

    #[test]
    fn ffi_abi_version_is_stable() {
        assert_eq!(espectro_engine_abi_version(), 2);
    }

    #[test]
    fn borrowed_subject_key_is_stable_and_nul_terminated() {
        let engine = Box::into_raw(Box::new(test_engine()));
        let key = unsafe { espectro_engine_subject_key_at(engine, 1) };
        assert!(!key.is_null());
        assert_eq!(
            unsafe { CStr::from_ptr(key) }.to_str().unwrap(),
            "personality:candidate"
        );
        unsafe { espectro_engine_free(engine) };
    }

    #[test]
    fn binary_rank_writes_exact_fixed_width_rows() {
        let engine = Box::into_raw(Box::new(test_engine()));
        let query = CString::new("personality:query").unwrap();
        let mut output = [f64::NAN; 5];
        let count =
            unsafe { espectro_engine_rank_f64(engine, query.as_ptr(), 0, output.as_mut_ptr(), 1) };
        assert_eq!(count, 1);
        assert_eq!(output, [1.0, 100.0, 12.0, 6.0, 1.0]);
        unsafe { espectro_engine_free(engine) };
    }

    #[test]
    fn binary_rank_rejects_small_capacity_without_partial_write() {
        let engine = Box::into_raw(Box::new(test_engine()));
        let query = CString::new("personality:query").unwrap();
        let mut output = [77.0; 5];
        let count =
            unsafe { espectro_engine_rank_f64(engine, query.as_ptr(), 0, output.as_mut_ptr(), 0) };
        assert_eq!(count, -1);
        assert_eq!(output, [77.0; 5]);
        let error = unsafe { CStr::from_ptr(espectro_engine_last_error()) }
            .to_str()
            .unwrap();
        assert!(error.contains("capacity too small"));
        unsafe { espectro_engine_free(engine) };
    }

    #[test]
    fn binary_rank_rejects_null_output_when_rows_exist() {
        let engine = Box::into_raw(Box::new(test_engine()));
        let query = CString::new("personality:query").unwrap();
        let count =
            unsafe { espectro_engine_rank_f64(engine, query.as_ptr(), 0, ptr::null_mut(), 1) };
        assert_eq!(count, -1);
        let error = unsafe { CStr::from_ptr(espectro_engine_last_error()) }
            .to_str()
            .unwrap();
        assert!(error.contains("pointer is null"));
        unsafe { espectro_engine_free(engine) };
    }

    #[test]
    fn subject_key_at_rejects_out_of_range_index() {
        let engine = Box::into_raw(Box::new(test_engine()));
        let key = unsafe { espectro_engine_subject_key_at(engine, 2) };
        assert!(key.is_null());
        let error = unsafe { CStr::from_ptr(espectro_engine_last_error()) }
            .to_str()
            .unwrap();
        assert!(error.contains("out of range"));
        unsafe { espectro_engine_free(engine) };
    }

    #[test]
    fn binary_rank_rejects_null_handle() {
        let query = CString::new("personality:query").unwrap();
        let count =
            unsafe { espectro_engine_rank_f64(ptr::null(), query.as_ptr(), 0, ptr::null_mut(), 0) };
        assert_eq!(count, -1);
    }
}
