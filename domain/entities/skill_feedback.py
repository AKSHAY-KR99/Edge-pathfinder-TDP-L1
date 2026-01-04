# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

class SkillFeedback(object):

    def __init__(
            self,
            candidate_id: str,
            skill_name: str,
            liked: bool,
            rank: int,
            feedback: str
    ):
        self.candidate_id = candidate_id
        self.skill_name = skill_name
        self.liked = liked
        self.rank = rank
        self.feedback = feedback
