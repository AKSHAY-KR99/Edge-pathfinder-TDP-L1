# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

class GradePreferences(object):

    def __init__(
            self,
            candidate_id: str,
            grade_id: str,
    ):
        self.candidate_id = candidate_id
        self.grade_id = grade_id
