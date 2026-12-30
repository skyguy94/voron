class TouchHome:
    cmd_TOUCH_HOME_help = "Touch the bed to home Z. Clean the nozzle and retry again if homing fails"

    def __init__(self, config):
        self.printer = config.get_printer()
        self.gcode = self.printer.lookup_object('gcode')
        gcode_macro = self.printer.load_object(config, 'gcode_macro')
        self.retries = config.getint('retries', 3, minval=0)
        self.touch_gcode = gcode_macro.load_template(config, 'touch_gcode', 'CARTOGRAPHER_TOUCH_HOME')
        self.clean_gcode = gcode_macro.load_template(config, 'clean_gcode')
        self.gcode.register_command('TOUCH_HOME', self.cmd_TOUCH_HOME,
                                    desc=self.cmd_TOUCH_HOME_help)

    def cmd_TOUCH_HOME(self, gcmd):
        retries = gcmd.get_int('RETRIES', self.retries, minval=0)
        attempt = 0
        while True:
            try:
                self.touch_gcode.run_gcode_from_command()
                return
            except self.printer.command_error:
                if self.printer.is_shutdown() or attempt >= retries:
                    raise
            attempt += 1
            gcmd.respond_info("Touch home failed, cleaning the nozzle for retry %d of %d." % (attempt, retries))
            context = self.clean_gcode.create_template_context()
            context['attempt'] = attempt
            self.clean_gcode.run_gcode_from_command(context)


def load_config(config):
    return TouchHome(config)
