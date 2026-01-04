# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from service_layer.services.base_mail_service import BaseMailServices
from service_layer.services.mail_service import MailService


class MailInterface:

    def __init__(self, mail_config_param: str = 'default'):
        self.mail_interface = eval('self.{}_obj()'.format(mail_config_param))

    def default_obj(self) -> BaseMailServices:
        return MailService()

