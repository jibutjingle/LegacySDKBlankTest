import collections
from datetime import datetime
import os
from queue import Queue, Empty
import subprocess
import sys
import threading


SCRIPTDIR = os.path.dirname(__file__)
RADISHEXE = os.path.join(SCRIPTDIR, "radish.exe")
if not os.path.isfile(RADISHEXE):
    RADISHEXE = os.path.join(SCRIPTDIR, "..", "..", "tools", "bin", "radish.exe")


class RadishConsole:
    @staticmethod
    def enqueue_output(out, queue, stop):
        while not stop.is_set():
            queue.put(out.read(1))

    def __init__(self, name, addr, port, system=None):
        self.name = name
        self.system = system
        self.stream = sys.stdout
        self.string_buffer = (
            "["
            + str(datetime.now()).split(".")[0].split(" ")[1]
            + " "
            + self.name
            + "]"
        )
        self.process = subprocess.Popen(
            [RADISHEXE, f"{addr}:{port}"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            encoding="ansi",
        )

        self.stdout_queue = Queue()
        self.stop_event = threading.Event()
        t = threading.Thread(
            target=self.enqueue_output,
            args=(self.process.stdout, self.stdout_queue, self.stop_event),
        )
        t.daemon = True  # thread dies with the program
        t.start()

    def close(self):
        self.stop_event.set()
        self.process.kill()
        self.process.stdin.close()
        self.process.stdout.close()
        self.process.wait(10)

    def write(self, data):
        self.process.stdin.write(data)
        timestamp = str(datetime.now()).split(".")[0].split(" ")[1]
        self.stream.write("[{} {}] {}".format(timestamp, self.name, data))
        self.process.stdin.flush()

    def read_until(self, match, timeout=None, return_data=False, mute=False):
        readbuffer = ""
        found = False
        if match == "":
            raise ValueError("match parameter can not be an empty string")
        # use deque for faster comparisons
        search_deque = collections.deque(maxlen=len(match))
        match_deque = collections.deque(match)

        time_is_out = threading.Event()
        timer = threading.Timer(timeout, lambda: time_is_out.set())
        timer.start()
        while not time_is_out.is_set():
            try:
                data = self.stdout_queue.get(timeout=timeout)
            except Empty:
                continue
            if data is None:
                continue
            if not mute:
                self.string_buffer += data
            readbuffer += data
            search_deque.append(data)
            if search_deque == match_deque:
                timer.cancel()
                if not mute:
                    if data == "\n":
                        self.stream.write(self.string_buffer)
                    else:
                        self.stream.write(self.string_buffer + "\n")
                    timestamp = str(datetime.now()).split(".")[0].split(" ")[1]
                    self.string_buffer = "[{} {}]".format(timestamp, self.name)
                found = True
                break
            if data == "\n":
                if not mute:
                    self.stream.write(self.string_buffer)
                    timestamp = str(datetime.now()).split(".")[0].split(" ")[1]
                    self.string_buffer = "[{} {}]".format(timestamp, self.name)
        if return_data:
            return found, readbuffer
        return found
