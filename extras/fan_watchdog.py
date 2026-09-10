import logging


class FanWatchdog:
    def __init__(self, config):
        self.printer = config.get_printer()
        self.reactor = self.printer.get_reactor()
        self.gcode = self.printer.lookup_object('gcode')
        gcode_macro = self.printer.load_object(config, 'gcode_macro')
        self.fan_name = config.get('fan')
        self.heater_name = config.get('heater', 'extruder')
        self.min_rpm = config.getfloat('min_rpm', 3000., above=0.)
        self.check_interval = config.getfloat('check_interval', 1., above=0.)
        self.stall_time = config.getfloat('stall_time', 6., above=0.)
        self.grace_time = config.getfloat('grace_time', 10., above=0.)
        self.stall_gcode = gcode_macro.load_template(config, 'stall_gcode')
        self.fan = None
        self.heater = None
        self.fan_on_temp = 50.
        self.stalled_for = 0.
        self.routine_sent = False
        self.last_rpm = None
        self.printer.register_event_handler("klippy:ready", self._handle_ready)

    def _handle_ready(self):
        self.fan = self.printer.lookup_object(self.fan_name)
        self.heater = self.printer.lookup_object('heaters').lookup_heater(self.heater_name)
        self.fan_on_temp = getattr(self.fan, 'heater_temp', 50.)
        self.reactor.register_timer(self._tick, self.reactor.NOW)

    def get_status(self, eventtime):
        return {'rpm': self.last_rpm, 'stalled_for': self.stalled_for,
                'routine_sent': self.routine_sent}

    def _run_stall_gcode(self, eventtime):
        try:
            self.gcode.run_script(self.stall_gcode.render())
        except Exception:
            logging.exception("fan_watchdog stall_gcode")

    def _tick(self, eventtime):
        if self.printer.is_shutdown():
            return self.reactor.NEVER
        heater = self.heater.get_status(eventtime)
        rpm = self.fan.get_status(eventtime).get('rpm')
        self.last_rpm = rpm
        hot = heater['target'] >= self.fan_on_temp and heater['temperature'] >= self.fan_on_temp
        if rpm is None or not hot or rpm >= self.min_rpm:
            self.stalled_for = 0.
            self.routine_sent = False
            return eventtime + self.check_interval
        self.stalled_for += self.check_interval
        if self.stalled_for >= self.stall_time + self.grace_time:
            self.printer.invoke_shutdown(
                "Hotend fan stopped (%d rpm) and the hotend heater was still on %.0f s after the stall was reported"
                % (rpm, self.grace_time))
            return self.reactor.NEVER
        if self.stalled_for >= self.stall_time and not self.routine_sent:
            self.routine_sent = True
            self.gcode.respond_info(
                "Hotend fan stalled at %d rpm for %.0f s with the hotend at %.0f C. Running the stall response."
                % (rpm, self.stalled_for, heater['temperature']))
            self.reactor.register_callback(self._run_stall_gcode)
        return eventtime + self.check_interval


def load_config(config):
    return FanWatchdog(config)
