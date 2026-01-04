# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form


from service_layer.services.base_mail_service import BaseMailServices


class MailService(BaseMailServices):

    def __init__(self):
        super().__init__()