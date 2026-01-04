# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from .exception_list import exceptions


class ErrorHandler(Exception):

    def __init__(self, *args):
        self.code = args[0]
        self.args = [str(a) for i, a in enumerate(args) if i is not 0]

    def __str__(self):
        return '{}: {}'.format(self.code, exceptions[self.code]['msg'].format(','.join(self.args)))