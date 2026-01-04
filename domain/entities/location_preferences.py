# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

class LocationPreferences(object):

    def __init__(
            self,
            candidate_id: str,
            location_id: str
    ):
        self.candidate_id = candidate_id
        self.location_id = location_id
