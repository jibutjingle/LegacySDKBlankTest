import os
import psutil
import re
import shutil
import subprocess
import time

# Base directory where the changing vrtex folders are located
live_var_path = os.path.join(os.environ.get("ARTANIM_DEPLOYMENT", " D:\\Deployment"), "live-var")

def find_vrtex_folder(base_path):
    """Find the folder in base_path that contains 'vrtex' in its name."""
    for folder_name in os.listdir(base_path):
        if "vrtex" in folder_name:
            return os.path.join(base_path, folder_name)
    raise Exception("No folder containing 'vrtex' found in the base path.")

def rm_live_var(monitoring_path):
    time.sleep(3)  # tempo to let vrtex start
    assert (
        os.system(
            f"python {os.path.join(os.path.dirname(__file__), 'stop.py')}"
        )
        == 0
    )
    subprocess.run(["net", "stop", "filebeat"])
    for _ in range(5):
        try:
            shutil.rmtree(monitoring_path)
        except (PermissionError, OSError):
            time.sleep(3)
            continue
        break
    subprocess.run(["net", "start", "filebeat"])
    assert (
        os.system(
            f"{os.path.join(os.environ['PUBLIC'], 'deploy-utils','deploy-utils.exe')} start"
        )
        == 0
    )

def test():
    vrtex_folder = find_vrtex_folder(live_var_path)
    monitoring_path = os.path.join(vrtex_folder, "monitoring")
    rm_live_var(live_var_path)
    time.sleep(10)

    for proc in psutil.process_iter():
        try:
            if "hostess.exe" in os.path.basename(proc.exe()).lower():
                proc.kill()
                break
        except (psutil.AccessDenied, psutil.NoSuchProcess, SystemError):
            pass

    
    vrtex_folder = find_vrtex_folder(live_var_path)
    monitoring_path = os.path.join(vrtex_folder, "monitoring")
    aflog_path = os.path.join(monitoring_path, "aflog")
    logfile = None
    for f in os.listdir(aflog_path):
        if ("vrtex" in f) and f.endswith(".aflog"):
            logfile = os.path.join(aflog_path, f)

    if logfile is None:
        raise Exception("Cannot find vrtex aflog file.")
    time.sleep(5)

    with open(logfile) as lf:
        assert re.search(
            r"ProcMonitor.+ERROR.+Process \(Hostess.+ with pid=\d+ has terminated with exit code=",
            lf.read(),
        )
        print("OK")

    rm_live_var(live_var_path)


if __name__ == "__main__":
    test()
