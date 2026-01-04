# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import optparse
from app import main


if __name__ == '__main__':
    """
        Parse the options to get WSGi container of choice, the debug mode, and the port number"
    """
    parser = optparse.OptionParser(usage="%prog [options]  or type %prog -h (--help)")

    parser.add_option('-p', '--port', help='Port on which to run service, defaults to 5050',
                      dest="app_port", type="int", default=5500)

    parser.add_option('-d', '--debug', help='When passed, sets app in debug mode', dest="debug_mode",
                      action="store_true", default=False)
    (options, args) = parser.parse_args()
    main(options)
