# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import Optional


class Location(object):

    def __init__(
            self,
            city: str,
            country: str,
            state: str,
            post_code: Optional[str],
            time_zone: Optional[str],
            is_active: Optional[bool]
    ):
        self.city = city
        self.country = country
        self.state = state
        self.post_code = post_code
        self.time_zone = time_zone
        self.is_active = is_active
