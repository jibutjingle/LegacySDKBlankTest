import datetime
import time
import os
import sys

try:
    import psutil
except:
    sys.exit(0)

PROCCESS_STOP_TIMEOUT = 120
PROCCESS_KILL_TIMEOUT = 30

def print_with_ts(msg):
    print(f"[{datetime.datetime.now()}] {msg}")

def wait_artanim_proc_stop(timeout):
    proc_stopped= False
    run_profile_proc=None
    start = time.time()

    #search for start-experience.ps1
    for proc in psutil.process_iter():
        try:
            for elt in proc.cmdline():
                if 'run_profile' in elt:
                    run_profile_proc=proc
        except (psutil.AccessDenied, OSError, SystemError, psutil.NoSuchProcess):
            pass
    
    if run_profile_proc:
        import socket
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.connect(('localhost', 8899))
                s.sendall(b'quit')
        except ConnectionRefusedError:
            pass
        while not(proc_stopped or (time.time() - start > timeout)):
            proc_stopped=True
            for proc in psutil.process_iter():
                try:
                    if os.path.join(os.environ.get('ARTANIM_DEPLOYMENT','D:\\Deployment'),'Experiences').lower() in proc.exe().lower():
                        proc_stopped=False
                        break
                except (psutil.AccessDenied, psutil.NoSuchProcess, SystemError, OSError):
                    pass
        try:
            run_profile_proc.kill()
        except psutil.NoSuchProcess:
            pass
    else:
        print_with_ts('no run_profile.exe or run_profile.pyw')
        return False
    return proc_stopped

def get_alive_processes():
    alive_processes = []
    for proc in psutil.process_iter():
        try:
            if os.path.join(os.environ.get('ARTANIM_DEPLOYMENT','D:\\Deployment'),'Experiences').lower() in proc.exe().lower():
                alive_processes.append(proc)
                break
        except (psutil.AccessDenied, psutil.NoSuchProcess, SystemError, OSError):
            pass
    return alive_processes

def artanim_proc_kill(timeout):
    alive_processes = get_alive_processes()
    for p in alive_processes:
        print_with_ts(f'{p.exe()} with with pid={p.pid} has not stopped and is going to be killed.')
            
    start = time.time()
    while not(len(alive_processes)==0 or (time.time() - start > timeout)):
        for proc in alive_processes:
            proc.kill()
        time.sleep(3)
        alive_processes = get_alive_processes()

    if len(alive_processes)>0:
        for p in alive_processes:
            print_with_ts(f'Can not kill : {p.exe()} with pid={p.pid}')
        return False

    print_with_ts(f'time to kill processes: {time.time() - start}')
    return True

def stop_artanim_proc():
    print_with_ts('Stop processes')
    if not wait_artanim_proc_stop(PROCCESS_STOP_TIMEOUT):
        print_with_ts('Kill processes')
        assert artanim_proc_kill(PROCCESS_KILL_TIMEOUT)
        sys.exit(3) # Exit with code 3 if process fails to stop but were killed successfully

if __name__=="__main__":
    stop_artanim_proc()
    