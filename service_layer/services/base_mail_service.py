# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form


import abc
from service_layer.controllers.mail_controller import MailController


class BaseMailServices(abc.ABC):
    def __init__(self):
        self.ms = MailController()