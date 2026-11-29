#![windows_subsystem = "windows"]
mod local_ai;

use tauri::Manager;

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _, _| {
            if let Some(window) = app.get_webview_window("main") {
                let _ = window.unminimize();
                let _ = window.set_focus();
            }
        }))
        .manage(local_ai::Runtime::default())
        .invoke_handler(tauri::generate_handler![
            local_ai::ai_status,
            local_ai::enable_ai
        ])
        .setup(|app| {
            if app.path().app_local_data_dir()?.join("ai-enabled").exists() {
                local_ai::start(app.handle());
            }
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("Could not start Virtual Quiz Bowl");
}
