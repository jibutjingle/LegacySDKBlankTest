"""Shut down Evoke.
   Example usage: python shutdown.py
"""
from __future__ import print_function
import os, socket, sys

from slack_sdk import WebClient

from vicon_core_api import Client
from evoke_api import ApplicationServices
import argparse

class SampleArgumentParser(argparse.ArgumentParser):
    """Command line argument parser for sample scripts."""

    def __init__(self, *args, **kwargs):
        """Initialize with common arguments."""
        super(SampleArgumentParser, self).__init__(*args, **kwargs)
        # All samples need to connect to the application instance, this can be on the local host machine or a remote host machine.
        self.add_argument('--host', help="Terminal server host IP address", default="localhost", type=str)
        # The default port for the Vicon Core API server is 52800. This can be changed by supplying a command line argument when starting the application:
        # Tracker4.exe --terminal-port=52801
        self.add_argument('--port', help="Terminal server port", default=52800, type=int)

def check_connected(client):
    """Check the client is connected to an instance of the application. Raise an error if it isn't."""
    if not client.connected:
        raise RuntimeError("Failed to connect to application at {}:{}".format(client.server_endpoint[0], client.server_endpoint[1]))


def send_slack_message(channel, text):
    client = WebClient(token=os.environ.get("SLACK_BOT_TOKEN"))
    client.chat_postMessage(channel="#"+channel, text=text)

if __name__ == '__main__':
    parser = SampleArgumentParser()
    args = parser.parse_args(sys.argv[1:])

    with Client(args.host, args.port) as client:
        check_connected(client)
        application_services = ApplicationServices(client)
            
        result, type, time_limeted, days = application_services.license_details()
        print(f"Evoke on {socket.gethostname()} : {days} days before the end of license")
        if days < 10:
            send_slack_message("buildbot-tests", f"Evoke on {socket.gethostname()} : {days} days before the end of license")
        