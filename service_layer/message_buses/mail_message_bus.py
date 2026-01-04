# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from service_layer.service_interfaces.mail_interface import MailInterface


class MailMessageBus:

    def __init__(
            self,
            mail_service: MailInterface
    ):
        self.mail_service = mail_service
