# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import List
from domain.events import pathfinder_events


class Certificate(object):

    def __init__(
            self,
            title: str,
            certificate_id: str,
            skills: List,
            certificate_url: str,
            image_url: str,
            valid_from: str,
            valid_to: str,
            issued_by: str,
            candidate_id: str,
            expires: bool,
            file_name: str,
            cand_cert_id: str
    ):
        self.title = title
        self.certificate_id = certificate_id
        self.skills = skills
        self.certificate_url = certificate_url
        self.image_url = image_url
        self.valid_from = valid_from
        self.valid_to = valid_to
        self.issued_by = issued_by
        self.candidate_id = candidate_id
        self.expires = expires
        self.file_name = file_name
        self.cand_cert_id = cand_cert_id
        self.events = []


    def update_candidate_profile_timestamp(self):
        self.events.append(
            pathfinder_events.UpdateCandidateProfileTimestamp(
                self.candidate_id
            )
        )
        return True

    def upsert_elastic(self):
        self.events.append(
            pathfinder_events.UpsertCandidateCertificateElastic(
                self.title, self.certificate_id, self.skills, self.certificate_url, self.image_url,
                self.valid_from, self.valid_to, self.issued_by, self.candidate_id, self.expires, self.file_name,
                self.cand_cert_id
            )
        )

    def update_elastic(self):
        self.events.append(
            pathfinder_events.UpdateCandidateCertificateElastic(
                self.title, self.certificate_id, self.skills, self.certificate_url, self.image_url,
                self.valid_from, self.valid_to, self.issued_by, self.candidate_id, self.expires, self.file_name,
                self.cand_cert_id
            )
        )

class DeleteCandidateCert(object):

    def __init__(
            self,
            cand_cert_id: str,
            cand_id: str
    ):
        self.cand_cert_id = cand_cert_id
        self.cand_id = cand_id
        self.events = []

    def delete_cand_cert_on_elastic(self):
        self.events.append(
                pathfinder_events.DeleteCandidateCertFromElastic(
                    self.cand_cert_id, self.cand_id
                )
        )
