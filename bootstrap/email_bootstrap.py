# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from service_layer.controllers.mail_controller import MailController
from service_layer.message_buses.mail_message_bus import MailMessageBus


def bootstrap() -> MailMessageBus:
    mail_service = MailController()
    return MailMessageBus(
        mail_service=mail_service
    )
