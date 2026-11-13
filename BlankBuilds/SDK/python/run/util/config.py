import os

projectdir = os.path.join(os.path.dirname(__file__), "..")
sdkroot = os.path.abspath(os.path.join(projectdir, "..", ".."))
sdkbin_path = os.path.join(sdkroot, "bin")
monitoring_path = os.path.join(sdkroot, "home", "monitoring")
config_path = os.path.join(sdkroot, "home", "config")

deployment_path = os.environ.get("ARTANIM_DEPOYMENT", "D:\\Deployment")
livevar_path = os.path.join(deployment_path, "live-var")

assert os.path.isdir(projectdir)
assert os.path.isdir(sdkroot)
assert os.path.isdir(sdkbin_path)
