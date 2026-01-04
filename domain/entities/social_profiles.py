# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

class SocialProfiles(object):

    def __init__(
            self,
            candidate_id: str,
            linkedin: str,
            twitter: str,
            stackoverflow: str,
            github: str
    ):
        self.candidate_id = candidate_id
        self.linkedin = linkedin
        self.twitter = twitter
        self.stackoverflow = stackoverflow
        self.github = github
