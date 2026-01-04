# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form


class VisaMaster(object):

    def __init__(
            self,
            visa_country: str,
            category: str,
            visa_type: str,
            description: str
    ):
        self.visa_country = visa_country
        self.category = category
        self.visa_type = visa_type
        self.description = description
