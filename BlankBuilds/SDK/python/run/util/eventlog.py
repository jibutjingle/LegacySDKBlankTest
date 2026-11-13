import codecs
from datetime import datetime
import os
import string
import sys
import time
import traceback
import win32con
import win32evtlog
import win32evtlogutil
import winerror

from util.logsystem import logger


def getAllEvents(basePath, last_hours):
    logtypes = ["System", "Application",]# "Security"]
    for logtype in logtypes:
        path = os.path.join(basePath, f"Windows-{logtype}.log")
        getEventLogs(logtype, path, last_hours)


def getEventLogs(logtype, logpath, last_hours):
    """
    Get the event logs according to the
    logtype (Example: Application) and save it to the appropriately
    named log file
    """
    logger.info(f"Logging Windows {logtype} events")
    log = codecs.open(logpath, encoding="utf-8", mode="w")
    line_break = "\n" + "-" * 80 + "\n"

    log.write(f"\nLog of {logtype} Events\n")
    log.write(f"Created: {time.ctime()}\n")
    log.write(line_break)
    begin_sec = time.time()
    hand = win32evtlog.OpenEventLog(None, logtype)
    total = win32evtlog.GetNumberOfEventLogRecords(hand)
    logger.info(f"Total events in {logtype} = {total}")
    flags = win32evtlog.EVENTLOG_BACKWARDS_READ | win32evtlog.EVENTLOG_SEQUENTIAL_READ
    events = win32evtlog.ReadEventLog(hand, flags, 0)
    evt_dict = {
        win32con.EVENTLOG_AUDIT_FAILURE: "EVENTLOG_AUDIT_FAILURE",
        win32con.EVENTLOG_AUDIT_SUCCESS: "EVENTLOG_AUDIT_SUCCESS",
        win32con.EVENTLOG_INFORMATION_TYPE: "EVENTLOG_INFORMATION_TYPE",
        win32con.EVENTLOG_WARNING_TYPE: "EVENTLOG_WARNING_TYPE",
        win32con.EVENTLOG_ERROR_TYPE: "EVENTLOG_ERROR_TYPE",
    }

    try:
        events = 1
        while events:
            events = win32evtlog.ReadEventLog(hand, flags, 0)

            for ev_obj in events:
                ev_time = ev_obj.TimeGenerated.Format()
                evt_id = str(winerror.HRESULT_CODE(ev_obj.EventID))

                event_datetime = datetime.strptime(ev_time, "%a %b %d %H:%M:%S %Y")
                if (
                    datetime.now() - event_datetime
                ).total_seconds() > last_hours * 3600:
                    break

                record = ev_obj.RecordNumber
                msg = win32evtlogutil.SafeFormatMessage(ev_obj, logtype)

                source = str(ev_obj.SourceName)
                if not ev_obj.EventType in evt_dict.keys():
                    evt_type = "unknown"
                else:
                    evt_type = str(evt_dict[ev_obj.EventType])
                log.write(f"Event Date/Time: {ev_time}\n")
                log.write(f"Event ID / Type: {evt_id} / {evt_type}\n")
                log.write(f"Record #{record}\n")
                log.write(f"Source: {source}\n")
                log.write(msg)
                log.write(line_break)
    except:
        logger.error(traceback.print_exc(sys.exc_info()))
    logger.info(f"Windows log creation finished. Location of log is {logpath}")
