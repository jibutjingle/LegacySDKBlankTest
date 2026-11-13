#!/usr/bin/env python
# coding: utf-8

import re
import statistics

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

from pprint import pprint


# # Enter the log file to parse
# %gui qt

# from PyQt5.QtWidgets import QFileDialog

# def gui_fname(dir=None):
#     """Select a file via a dialog and return the file name."""
#     if dir is None: dir ='./'
#     fname = QFileDialog.getOpenFileName(None, "Select data file...", 
#                 dir, filter="All files (*);; SM Files (*.sm)")
#     return fname[0]

# fname = gui_fname()
fname1 = r"D:\temp\_CameraLayout_TEST\result\pod1\pod1-out.log"
fname2 = r"D:\temp\_CameraLayout_TEST\result\pod2\pod2-out.log"

def plot (fname, title =""):
    # # Parse and print data
    data_dict = {}
    current_camera = None
    with open(fname) as f:
        for line in f:
            m = re.search(r"Test disabling : (.+)", line)
            if m : 
                current_camera = m.group(1)
                if not data_dict.get(current_camera):
                    data_dict[current_camera]= []

            m = re.search(r"Total number of occluded subjects: (\d+)", line)
            if m : 
                data_dict[current_camera].append(int(m.group(1)))

    pprint(data_dict)

    mean_dict = {}
    stdev_dict = {}

    for k, v in data_dict.items():
        mean_dict[k] = statistics.mean(v)
        
    for k, v in data_dict.items():
        stdev_dict[k] = statistics.stdev(v)

    mean_nothing = mean_dict['nothing']
    mean_dict.pop('nothing')
    stdev_dict.pop('nothing')

    cam = mean_dict.keys()
    val = [(x-mean_nothing) for x in  mean_dict.values()]
    standard_dev = [int(x) for x in stdev_dict.values()]

    plt.rcdefaults()
    fig, ax = plt.subplots()
    print(standard_dev)
    ax.barh(np.arange(len(mean_dict.keys())), val, xerr =standard_dev ,color='y')
    ax.set_yticks(np.arange(len(mean_dict.keys())))
    ax.set_yticklabels(cam)
    ax.set_xlabel('Difference between number occluded objects and mean occluded objects with all cameras')
    ax.set_ylabel('camera disabled URN')
    ax.set_title(title)

    plt.style.use('seaborn')
    plt.draw()
    return plt

if __name__ == "__main__":
    fname1 = r"D:\temp\_CameraLayout_TEST\result\pod1\pod1-out.log"
    fname2 = r"D:\temp\_CameraLayout_TEST\result\pod2\pod2-out.log"
    p1 =plot(fname1, "camera layout test Alien Zoo")
    p2 =plot(fname2, "camera layout test The Blue")
    p1.show()
