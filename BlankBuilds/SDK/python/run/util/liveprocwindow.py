import os
import asyncio
import threading
from tkinter import *
# from tkinter 

class LiveProcessMonitor:
    def __init__(self):
        self.master = Tk()
        # this removes the maximize button
        self.master.overrideredirect(1)

        w=150
        h=200
        self.master.geometry(f"{w}x{h}")
        # get screen width and height
        ws = self.master.winfo_screenwidth() # width of the screen
        hs = self.master.winfo_screenheight() # height of the screen

        self.master.geometry('%dx%d+%d+%d' % (w, h, ws-w, hs-h-60))

        self.listbox = Listbox(
            self.master,
            activestyle='none',
            bg='white smoke',
            fg='dark slate grey',
            font=('Segoe UI',10)

            )
        self.listbox.pack()
        self.master.bind("<<LiveProcChange>>", self.update_list)
        self.master.bind("<FocusOut>", self.app_lost_focus)
        self.listbox.bind("<Double-Button-1>", self.open_item)

        self.stop_monitoring = threading.Event()
        self.monitor_thread = threading.Thread(
            target=lambda: asyncio.run(self.monitoring_loop())
        )
        self.monitor_thread.start()
        mainloop()
        self.stop_monitoring.set()

    def update_list(self, event):
        self.listbox.delete(0, END)
        for item in self.filelist:
            self.listbox.insert(END, item)

    def open_item(self, event):
        item = self.listbox.get(self.listbox.curselection())
        pid = item.split(".")[1]
        aflogdir = os.path.join(os.environ["ARTANIM_HOME"], "monitoring", "aflog")
        logfiles = [
            f
            for f in os.listdir(
                aflogdir
            )
            if f.endswith(f"{pid}.aflog")
        ]
        assert len(logfiles)==1
        os.startfile(os.path.join(aflogdir,logfiles[0]))

    def app_lost_focus(self, event):
        self.master.destroy()

    async def pathmonitor(self, path):
        self.filelist = os.listdir(path)
        self.master.event_generate("<<LiveProcChange>>")
        while not self.stop_monitoring.is_set():
            new_filelist = os.listdir(path)
            if set(self.filelist) != set(new_filelist):
                self.filelist = new_filelist
                self.master.event_generate("<<LiveProcChange>>")
            await asyncio.sleep(1)

    async def monitoring_loop(self):
        while not self.stop_monitoring.is_set():
            await self.pathmonitor(
                os.path.join(os.environ["ARTANIM_HOME"], "appdata", "LiveProcesses")
            )

if __name__ == "__main__":
    LiveProcessMonitor()
