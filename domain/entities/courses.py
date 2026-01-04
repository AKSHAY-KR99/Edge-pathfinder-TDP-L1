# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

class Courses(object):

    def __init__(
            self,
            course_id: str,
            course_type: str,
            image_url: str,
            duration: int,
            course_name: str,
            provider: str
    ):
        self.course_id: course_id
        self.course_type: course_type
        self.image_url: image_url
        self.duration: duration
        self.course_name: course_name
        self.provider: provider
