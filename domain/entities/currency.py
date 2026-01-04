# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

class Currency(object):

    def __init__(
            self,
            currency_name: str,
            value: int
    ):
        self.currency_name = currency_name
        self.value = value
