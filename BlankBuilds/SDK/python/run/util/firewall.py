import ctypes
import os
import subprocess
import time

from util.logsystem import logger

class FirewallServices:
    def delete_rule(self, rulename):
        cmd = f'netsh advfirewall firewall delete rule name="{rulename}"'
        logger.info(cmd)
        return subprocess.call(cmd, shell=True)

    def add_rule(self, rulename, direction, localport):
        cmd = f'netsh advfirewall firewall add rule name="{rulename}" dir={direction} action=allow protocol=UDP localport={localport} profile=private,public'
        logger.info(cmd)
        subprocess.check_call(cmd, shell=True)

    def setup_firewall(self, domain_id):
        """
        Add rules to open port used by RTI:
        https://community.rti.com/kb/what-network-port-numbers-does-rti-connext-use
        """
        base_port = lambda domain_id: 7400 + (250 * domain_id)
        min_port = base_port(domain_id)
        max_port = base_port(domain_id + 1) - 1

        # set firewall in
        in_rule_name = f"Dreamscape Experience (In) - {domain_id}"
        self.delete_rule(in_rule_name)
        self.add_rule(in_rule_name, "in", f"{min_port}-{max_port}")

        # set firewall out
        out_rule_name = f"Dreamscape Experience (Out) - {domain_id}"
        self.delete_rule(out_rule_name)
        self.add_rule(out_rule_name, "out", f"{min_port}-{max_port}")
