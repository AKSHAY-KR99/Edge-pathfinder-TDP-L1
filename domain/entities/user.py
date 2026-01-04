# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

""" user module"""


class User(object):
    """This is a class for a user."""

    def __init__(
            self,
            candidate_id: str,
            username: str,
            password: str,
            active: bool,
            verification: bool,
            tenant_id: str,
            client_id: str,
            app_id: str
    ):
        self.candidate_id = candidate_id
        self.username = username
        self.password = password
        self.active = active
        self.verification = verification
        self.tenant_id = tenant_id
        self.client_id = client_id
        self.app_id = app_id


