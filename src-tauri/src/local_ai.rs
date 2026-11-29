use serde::Serialize;
use std::fs;
use std::io::{BufRead, BufReader, Write};
use std::os::windows::io::{AsRawHandle, FromRawHandle, OwnedHandle};
use std::os::windows::process::CommandExt;
use std::path::Path;
use std::process::{Child, Command, Stdio};
use std::sync::{Arc, Mutex};
use tauri::{AppHandle, Manager, State};
use windows_sys::Win32::System::JobObjects::*;
use windows_sys::Win32::System::Threading::CREATE_NO_WINDOW;

#[derive(Clone, Default, Serialize)]
pub struct Status {
    phase: &'static str,
    message: String,
    port: Option<u16>,
    token: Option<String>,
}

pub struct Runtime(Arc<Mutex<Status>>);

impl Default for Runtime {
    fn default() -> Self {
        Self(Arc::new(Mutex::new(Status {
            phase: "off",
            ..Status::default()
        })))
    }
}

#[tauri::command]
pub fn ai_status(state: State<Runtime>) -> Status {
    state.0.lock().unwrap().clone()
}

#[tauri::command]
pub fn enable_ai(app: AppHandle) -> Result<(), String> {
    let data = app.path().app_local_data_dir().map_err(|e| e.to_string())?;
    fs::create_dir_all(&data)
        .and_then(|_| fs::write(data.join("ai-enabled"), b"1"))
        .map_err(|e| e.to_string())?;
    start(&app);
    Ok(())
}

pub fn start(app: &AppHandle) {
    let state = app.state::<Runtime>().0.clone();
    {
        let mut status = state.lock().unwrap();
        if matches!(status.phase, "working" | "ready") {
            return;
        }
        *status = Status {
            phase: "working",
            message: "Starting local AI".into(),
            ..Status::default()
        };
    }
    let app = app.clone();
    std::thread::spawn(move || {
        let result = run(&app, &state);
        let message = result
            .err()
            .unwrap_or_else(|| "Local AI stopped. Retry setup.".into());
        *state.lock().unwrap() = Status {
            phase: "error",
            message,
            ..Status::default()
        };
    });
}

// The worker waits on stdin until it belongs to this job. Closing the game also
// stops its downloads, inference workers, and any private Ollama it started.
fn own_worker(child: &Child) -> std::io::Result<OwnedHandle> {
    unsafe {
        let raw = CreateJobObjectW(std::ptr::null(), std::ptr::null());
        if raw.is_null() {
            return Err(std::io::Error::last_os_error());
        }
        let job = OwnedHandle::from_raw_handle(raw);
        let mut limits: JOBOBJECT_EXTENDED_LIMIT_INFORMATION = std::mem::zeroed();
        limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        if SetInformationJobObject(
            raw,
            JobObjectExtendedLimitInformation,
            std::ptr::from_ref(&limits).cast(),
            std::mem::size_of_val(&limits) as u32,
        ) == 0
            || AssignProcessToJobObject(raw, child.as_raw_handle()) == 0
        {
            return Err(std::io::Error::last_os_error());
        }
        Ok(job)
    }
}

fn run(app: &AppHandle, state: &Mutex<Status>) -> Result<(), String> {
    let data = app.path().app_local_data_dir().map_err(|e| e.to_string())?;
    let resources = app.path().resource_dir().map_err(|e| e.to_string())?;
    let log = fs::File::create(data.join("ai-setup.log")).map_err(|e| e.to_string())?;
    let token = uuid::Uuid::new_v4().to_string();
    let windows = std::env::var_os("SystemRoot").ok_or("Windows directory is missing")?;
    let powershell = Path::new(&windows).join("System32/WindowsPowerShell/v1.0/powershell.exe");
    let mut command = Command::new(powershell);
    command
        .args([
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
        ])
        .arg(resources.join("start-ai.ps1"))
        .arg(&data)
        .arg(&resources)
        .env("VQB_SESSION_TOKEN", &token)
        .env("PYTHONUNBUFFERED", "1")
        .creation_flags(CREATE_NO_WINDOW)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(log);
    let mut child = command.spawn().map_err(|e| e.to_string())?;
    let _job = own_worker(&child).map_err(|e| {
        let _ = child.kill();
        e.to_string()
    })?;
    child
        .stdin
        .take()
        .unwrap()
        .write_all(b"start\n")
        .map_err(|e| e.to_string())?;
    let mut failure = None;
    for line in BufReader::new(child.stdout.take().unwrap()).lines() {
        let line = line.map_err(|e| e.to_string())?;
        if let Some(message) = line.strip_prefix("STEP ") {
            state.lock().unwrap().message = message.to_owned();
        } else if let Some(message) = line.strip_prefix("ERROR ") {
            failure = Some(message.to_owned());
        } else if let Some(port) = line.strip_prefix("READY ") {
            let port = port
                .parse::<u16>()
                .map_err(|_| "Invalid local service port")?;
            *state.lock().unwrap() = Status {
                phase: "ready",
                message: "Local AI is ready".into(),
                port: Some(port),
                token: Some(token.clone()),
            };
        }
    }
    let _ = child.wait();
    Err(failure
        .unwrap_or_else(|| "Local AI stopped. See ai-setup.log in the app data folder.".into()))
}
