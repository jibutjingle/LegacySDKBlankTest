import os, sys
from pathlib import Path

"""
Test firewall
"""
sys.path.append(os.getcwd())

from util.firewall import FirewallServices


def test_dommain_id():
    firewall_services = FirewallServices(
        os.path.join(
            os.path.dirname(__file__),
            "..\\..\\..\\bin\\Releasex64",
            "artanim-native.dll",
        )
    )

    domain_id = firewall_services.get_domain_id()
    assert domain_id >= 0
    assert domain_id <= 90


"""
Test timezone
"""
import util.timezone as tz


def test_tz():
    assert tz.set("blablabla").returncode != 0
    assert tz.set(tz.get()).returncode == 0


"""
Test audiocore
"""
import util.audiocore as audiocore


def test_audiocore():
    assert audiocore.getDefaultRenderFriendlyName() != ""
    assert audiocore.getDefaultRenderDesc() != ""

    assert audiocore.getDefaultCaptureFriendlyName() != ""
    assert audiocore.getDefaultCaptureDesc() != ""

"""
Test archive_monitoring
"""
import util.archive_monitoring


def test_archive_monitoring():
    zipfilename = util.archive_monitoring.main()
    assert Path(zipfilename).exists()
    Path(zipfilename).unlink()

"""
Test EOD
"""
from util.config import monitoring_path, projectdir
os.environ["ARTANIM_DEPLOYMENT"] = os.path.join(projectdir, 'test', 'deployment')
import run_profile
from run_profile import VrtexCodes, ProfileRunner

def test_EOD():
    for zf in [
        os.path.join(monitoring_path, f)
        for f in os.listdir(monitoring_path)
        if f.endswith(".zip")
    ]:
        Path(zf).unlink()

    ProfileRunner.vrtex_terminated(VrtexCodes.ARCHIVEMONITORING.value)
    archives =[
        os.path.join(monitoring_path, f)
        for f in os.listdir(monitoring_path)
        if f.endswith(".zip")
    ]
    assert (len(archives)==1)

    testfile = Path(f"{os.environ['ARTANIM_DEPLOYMENT']}/EOD/test")
    if testfile.exists():
        testfile.unlink()
    outputfile = Path(f"{os.environ['ARTANIM_DEPLOYMENT']}/EOD/output.txt")
    if outputfile.exists():
        outputfile.unlink()
    ProfileRunner.vrtex_terminated(VrtexCodes.UPLOADARCHIVES.value)
    uploadpath = Path(f"{os.environ['ARTANIM_DEPLOYMENT']}/EOD/upload.txt")
    assert uploadpath.exists()
    with uploadpath.open('r') as f:
        assert f.readline().strip() == archives[0]
    assert testfile.exists()
    assert outputfile.exists()
    




