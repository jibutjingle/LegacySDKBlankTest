#!python2
"""Print serial numbers of devices connected to an instance of Evoke.
   Example usage: print_system_serial_numbers.py"""
import argparse
import sys, os, time
import subprocess

from vicon_core_api import Client
from evoke_api import CameraDeviceServices, RadioDeviceServices, ClusterDeviceServices

FNULL = open(os.devnull, 'w')

def test(recording_file, recording_time, csvfile, startframe, stopframe):
    p1 =subprocess.Popen(
        "vvsCL.exe -x2d {} -time {}".format(recording_file, recording_time),
        stdout=FNULL
        )
    p2 =subprocess.Popen(
        "D:/Rachid/vicon-data-stats/vicon-data-stats.exe localhost:801  {} {} {}".format(csvfile, startframe, stopframe)
    )
    p1.wait()
    p2.wait()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', help="Evoke host IP address", default="localhost", type=str)
    parser.add_argument('--port', help="Evoke host port", default=52800, type=int)
    args = parser.parse_args(sys.argv[1:])


    # Connect Vicon Core API client to the application.
    client = Client(args.host, args.port)
    if not client.connected:
        print 'Failed to connect to Evoke at ' + args.host + ':' + str(args.port)
        sys.exit()

    # Create required Evoke API services.
    services = CameraDeviceServices(client)
    result, device_urns = services.device_list()
    if not result:
        print 'Failed to get device list, aborting.'
        exit()

    for i in range(100):
        for device_urn in device_urns:
            services.set_enabled(device_urn, True)
        print "Test disabling : nothing"
        test(
                "C:\Users\Public\Documents\Vicon\Evoke1.x\Captures\MPFull.x2d",
                "540",
                "D:/Rachid/vicon-data-stats/nothing_disabled.csv",
                "500",
                "95000"
            )

        for device_urn in device_urns:
            print "Test disabling : {}".format(device_urn)
            services.set_enabled(device_urn, False)
            test(
                "C:\Users\Public\Documents\Vicon\Evoke1.x\Captures\MPFull.x2d",
                "540",
                "D:/Rachid/vicon-data-stats/{}_disabled.csv".format(device_urn.replace(':', '')),
                "500",
                "95000"
            )
            services.set_enabled(device_urn, True)

    print ''
    client.stop()

        


