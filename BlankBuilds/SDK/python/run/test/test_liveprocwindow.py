import os
from util.liveprocwindow import LiveProcessMonitor

def test_liveprocwindow():
    os.environ['ARTANIM_HOME'] = os.path.join(os.path.dirname(__file__), 'deployment', 'Runtime', 'SDK', 'home')
    LiveProcessMonitor()