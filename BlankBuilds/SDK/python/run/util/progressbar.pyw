import argparse
import sys
import tkinter
from tkinter import ttk


def progressbar(text):
    root = tkinter.Tk()
    root.overrideredirect(True)
    windowWidth = root.winfo_reqwidth()
    windowHeight = root.winfo_reqheight()
    positionRight = int(root.winfo_screenwidth()/2 - windowWidth/2)
    positionDown = int(root.winfo_screenheight()/2 - windowHeight/2)
    width =len(text)*11 if len(text)>20 else 20*11
    root.geometry(newGeometry="%dx%d%+d%+d" % (width , 80, positionRight, positionDown))

    frame = ttk.Frame(borderwidth=0)
    frame.pack(expand=True, fill=tkinter.BOTH, side=tkinter.TOP)

    progressbar = ttk.Progressbar(frame, orient="horizontal", mode="indeterminate")
    progressbar.pack(expand=True, fill=tkinter.BOTH, side=tkinter.LEFT, padx=3, pady=3)
    progressbar.start(25)

    label = ttk.Label(root, text=text, font=("Helvetica", 16))
    label.pack()
    root.mainloop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--text")
    args = parser.parse_args()
    progressbar(args.text)
