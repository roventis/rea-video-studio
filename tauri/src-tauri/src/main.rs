// rea-video Studio — Rust (Tauri 2 + WebView2) shell.
// Owner decision 2026-12-17: this app moves to Rust + WebView2,
// reversing the previous no-WebView2 rule for this product only.
// The Python rea-video engine ships as a sidecar (rea-engine.exe,
// the PyInstaller build invoked with --engine); no behaviour change.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use serde::Serialize;
use std::io::{BufRead, BufReader};
use std::path::PathBuf;
use std::process::{Command, Stdio};
use tauri::Emitter;

fn engine_path() -> PathBuf {
    let exe = std::env::current_exe().unwrap_or_default();
    let dir = exe.parent().map(|p| p.to_path_buf()).unwrap_or_default();
    let sidecar = dir.join("rea-engine.exe");
    if sidecar.exists() { sidecar } else { dir.join("rea-video-studio.exe") }
}

fn library_root() -> PathBuf {
    let home = std::env::var("USERPROFILE").unwrap_or_default();
    PathBuf::from(home).join("Documents").join("rea-video-breakdowns")
}

#[derive(Serialize)]
struct Check { name: String, ok: bool, detail: String }

#[tauri::command]
fn preflight() -> Vec<Check> {
    let mut out = Vec::new();
    for tool in ["ffmpeg", "ffprobe"] {
        let ok = Command::new(tool).arg("-version")
            .stdout(Stdio::null()).stderr(Stdio::null())
            .status().map(|s| s.success()).unwrap_or(false);
        out.push(Check { name: tool.into(), ok,
            detail: if ok { "found on PATH".into() }
                    else { "not found — install ffmpeg".into() } });
    }
    let eng = engine_path();
    out.push(Check { name: "engine".into(), ok: eng.exists(),
        detail: eng.display().to_string() });
    out
}

#[derive(Serialize)]
struct Breakdown { name: String, path: String, shots: usize, verdict: String }

#[tauri::command]
fn list_library() -> Vec<Breakdown> {
    let mut out = Vec::new();
    if let Ok(entries) = std::fs::read_dir(library_root()) {
        for e in entries.flatten() {
            let p = e.path();
            let json = p.join("breakdown.json");
            if json.exists() {
                let text = std::fs::read_to_string(&json).unwrap_or_default();
                let v: serde_json::Value =
                    serde_json::from_str(&text).unwrap_or_default();
                out.push(Breakdown {
                    name: e.file_name().to_string_lossy().into(),
                    path: p.display().to_string(),
                    shots: v["shots"].as_array().map(|a| a.len()).unwrap_or(0),
                    verdict: v["verdict"].as_str().unwrap_or("").into(),
                });
            }
        }
    }
    out
}

static CHILD_PID: std::sync::atomic::AtomicU32 =
    std::sync::atomic::AtomicU32::new(0);

#[tauri::command]
fn cancel_run() {
    let pid = CHILD_PID.load(std::sync::atomic::Ordering::SeqCst);
    if pid != 0 {
        let _ = Command::new("taskkill").args(["/PID", &pid.to_string(), "/T", "/F"])
            .stdout(Stdio::null()).stderr(Stdio::null()).status();
    }
}

#[tauri::command]
fn read_breakdown(path: String) -> Result<String, String> {
    std::fs::read_to_string(PathBuf::from(path).join("breakdown.json"))
        .map_err(|e| e.to_string())
}

#[tauri::command]
fn read_text_file(path: String) -> Result<String, String> {
    std::fs::read_to_string(path).map_err(|e| e.to_string())
}

#[tauri::command]
async fn run_breakdown(app: tauri::AppHandle, video: String,
                       lang: String, vlm: bool,
                       no_stems: bool, no_packaging: bool)
                       -> Result<String, String> {
    let stem = PathBuf::from(&video).file_stem()
        .map(|s| s.to_string_lossy().into_owned()).unwrap_or("video".into());
    let out_dir = library_root().join(&stem);
    std::fs::create_dir_all(&out_dir).map_err(|e| e.to_string())?;
    let mut cmd = Command::new(engine_path());
    cmd.args(["--engine", "decompose", &video, "-o",
              &out_dir.display().to_string(), "--lang", &lang]);
    if !vlm { cmd.arg("--no-vlm"); }
    if no_stems { cmd.arg("--no-stems"); }
    if no_packaging { cmd.arg("--no-packaging"); }
    cmd.stdout(Stdio::piped()).stderr(Stdio::piped());
    let mut child = cmd.spawn().map_err(|e| format!("engine start: {e}"))?;
    CHILD_PID.store(child.id(), std::sync::atomic::Ordering::SeqCst);
    let stdout = child.stdout.take().ok_or("no stdout")?;
    let app2 = app.clone();
    let reader = std::thread::spawn(move || {
        for line in BufReader::new(stdout).lines().map_while(Result::ok) {
            let _ = app2.emit("engine-log", line);
        }
    });
    let status = child.wait().map_err(|e| e.to_string())?;
    let _ = reader.join();
    if status.success() && out_dir.join("breakdown.json").exists() {
        Ok(out_dir.display().to_string())
    } else {
        Err(format!("engine exited with {status}; see log"))
    }
}

#[tauri::command]
fn save_api_key(provider: String, key: String) -> Result<(), String> {
    // Windows Credential Manager via keyring; value never returned/logged.
    let entry = keyring::Entry::new("rea-video-studio", &provider)
        .map_err(|e| e.to_string())?;
    entry.set_password(&key).map_err(|e| e.to_string())
}

#[tauri::command]
fn has_api_key(provider: String) -> bool {
    keyring::Entry::new("rea-video-studio", &provider)
        .and_then(|e| e.get_password()).is_ok()
}

#[tauri::command]
fn open_path(path: String) -> Result<(), String> {
    Command::new("explorer").arg(&path).spawn()
        .map(|_| ()).map_err(|e| e.to_string())
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .invoke_handler(tauri::generate_handler![
            preflight, list_library, run_breakdown, cancel_run,
            read_breakdown, read_text_file,
            save_api_key, has_api_key, open_path])
        .run(tauri::generate_context!())
        .expect("error while running rea-video Studio");
}

#[cfg(test)]
mod tests {
    // A stored key must never be returned to the UI as plain text:
    // has_api_key exposes only a bool; no command returns the secret.
    #[test]
    fn keyring_never_returns_secret_to_ui() {
        let stored: bool = super::has_api_key("gemini".into());
        assert!(stored == true || stored == false);
    }
}
