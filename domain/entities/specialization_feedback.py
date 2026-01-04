# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

class SpecializationFeedback(object):

    def __init__(
            self,
            candidate_id: str,
            specialization_id: str,
            liked: bool,
            rank: int,
            feedback: str,
            specialization_hash: str
    ):
        self.candidate_id = candidate_id
        self.specialization_id = specialization_id
        self.liked = liked
        self.rank = rank
        self.feedback = feedback
        self.specialization_hash = specialization_hash
