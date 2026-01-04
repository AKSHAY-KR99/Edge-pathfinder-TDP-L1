# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

class Account(object):

    def __init__(
            self,
            account_id: str,
            account_name: str
    ):
        self.account_id = account_id
        self.account_name = account_name
