# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import abc


class ElasticRepository(abc.ABC):

    def __init__(self):
        self.seen = set()

    def upsert_job(self, body: dict, doc_id: str):
        return self._upsert_job(body, doc_id)

    def job_search(self, query: dict, source: list):
        return self._job_search(query, source)

    def job_count(self, query: dict ):
        return self._job_count(query)

    def upsert_candidate(self, body: dict, doc_id: str):
        return self._upsert_candidate(body, doc_id)

    def get_candidate_by_id(self, doc_id: str):
        return self._get_candidate_by_id(doc_id)

    def upsert_applications(self, body: dict, doc_id: str):
        return self._upsert_applications(body, doc_id)

    def delete_candidate_visa(self, query: dict, doc_id: str):
        return self._delete_candidate_visa(query, doc_id)

    def update_candidate_visa(self, query: dict, doc_id: str):
        return self._update_candidate_visa(query, doc_id)

    def delete_candidate_cert(self, query: dict, doc_id: str):
        return self._delete_candidate_cert(query, doc_id)

    def update_candidate_cert(self, query: dict, doc_id: str):
        return self._update_candidate_cert(query, doc_id)

    def delete_candidate_education(self, query: dict, doc_id: str):
        return self._delete_candidate_education(query, doc_id)

    def update_candidate_education(self, query: dict, doc_id: str):
        return self._update_candidate_education(query, doc_id)

    def delete_candidate_project(self, query: dict, doc_id: str):
        return self._delete_candidate_project(query, doc_id)

    def update_candidate_project(self, query: dict, doc_id: str):
        return self._update_candidate_project(query, doc_id)

    def delete_candidate_skill(self, query: dict, doc_id: str):
        return self._delete_candidate_skill(query, doc_id)

    def update_candidate_skill(self, query: dict, doc_id: str):
        return self._update_candidate_skill(query, doc_id)

    def delete_candidate_work_exp(self, query: dict, doc_id: str):
        return self._delete_candidate_work_exp(query, doc_id)

    def update_candidate_work_exp(self, query: dict, doc_id: str):
        return self._update_candidate_work_exp(query, doc_id)

    @abc.abstractmethod
    def _upsert_job(self, body: dict, doc_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _job_search(self, query: dict, source: list):
        raise NotImplementedError

    @abc.abstractmethod
    def _job_count(self, query: dict):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_candidate(self, body: dict, doc_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _get_candidate_by_id(self, doc_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _upsert_applications(self, body: dict, doc_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _delete_candidate_visa(self, query: dict, doc_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_candidate_visa(self, query: dict, doc_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _delete_candidate_cert(self, query: dict, doc_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_candidate_cert(self, query: dict, doc_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _delete_candidate_education(self, query: dict, doc_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_candidate_education(self, query: dict, doc_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _delete_candidate_project(self, query: dict, doc_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_candidate_project(self, query: dict, doc_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _delete_candidate_skill(self, query: dict, doc_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _update_candidate_skill(self, query: dict, doc_id: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _delete_candidate_work_exp(self, query: dict, doc_id: str):
        raise NotImplementedError

    def _update_candidate_work_exp(self, query: dict, doc_id: str):
        raise NotImplementedError