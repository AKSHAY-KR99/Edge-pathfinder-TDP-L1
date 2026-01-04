class TenantAccessController(object):

    def __init__(self, tenant_id: str):
        from app import app
        self.tenant_access_control = app.config['TENANT_ACCESS_CONTROL']
        self.tenant_id = tenant_id

    def get_resume_mandate_param(self):
        return self.tenant_access_control.get(self.tenant_id,'').\
            get('features','').get('smartjobs','').get('is_resume_mandatory_to_apply', True)

    def get_sec_skill_mandate_param(self):
        return self.tenant_access_control.get(self.tenant_id, ''). \
            get('features', '').get('smartjobs', '').get('is_secondary_skill_mandatory_to_apply', True)

    def get_valid_job_status_param(self):
        return self.tenant_access_control.get(self.tenant_id,'').\
            get('features','').get('smartjobs','').get('valid_job_status', [])

    def get_group_sbu_param(self):
        return self.tenant_access_control.get(self.tenant_id, {}).\
            get('features', {}).get('smartjobs',{}).get('standard_filters',{}).get('group_sbu', False)

    def get_profile_completion_param(self):
        return self.tenant_access_control.get(self.tenant_id, '').\
            get('features','').get('smartjobs','').get('profile_completion_percent')

    def get_hm_info_param(self):
        return self.tenant_access_control.get(self.tenant_id,'').get('is_hm_info_required',False)

    def get_project_info_param(self):
        return self.tenant_access_control.get(self.tenant_id, {}).get('is_project_information_needed', False)

    def get_sbu_present_param(self):
        return self.tenant_access_control.get(self.tenant_id, {}).get('is_group_sbu_table_present', False)

    def get_job_role_param(self):
        return self.tenant_access_control.get(self.tenant_id, {}).get('is_job_custom_table_present', False)

    def get_suggestion_filters(self, entity=None):
        return self.tenant_access_control.get(self.tenant_id, {}).get('features', {}).get('suggestion_filters', {}).get(entity, {})

    def get_project_manager_required_param(self):
        return self.tenant_access_control.get(self.tenant_id, {}).get('project_manager_required', False)

    def get_bench_statuses(self):
        return self.tenant_access_control.get(self.tenant_id, {}).get('bench_statuses', [])

    def get_filter_job_code_query(self, candidate):
        candidate = candidate['_source']
        country = candidate.get('location', {}).get('country')

        fetched_queries = self.tenant_access_control.get(self.tenant_id,{}).get('query_to_fetch_demand', [])
        if fetched_queries:
            for k, v in fetched_queries.items():
                if candidate.get("l2_code") in v['code']:
                    return v['matched_query']
                elif candidate.get("l0_code") in v['code'] and country.lower() in v.get('country', []):
                    return v['matched_query']
                elif candidate.get("l0_code") in v['code']:
                    matched_query = None
                    if candidate.get("cwl_code") in v.get('NV_check', {}).get('cwl_codes', []):
                        matched_query = v.get('NV_check', {}).get("matched_query", [])
                        matched_query.append({"terms":{"location.country":[country.lower()]}})
                        matched_query.extend(v['matched_query'])
                        return matched_query
                    if v.get('country_check'):
                        matched_query = v['matched_query']
                        matched_query.append({"terms":{"location.country":[country.lower()]}})
                        return matched_query
                    return v['matched_query']
        return []

    def get_exclude_expired_jobs_param(self):
        return self.tenant_access_control.get(self.tenant_id, ''). \
            get('features', '').get('smartjobs', '').get('exclude_expired_jobs', False)

    def get_cdp_mask(self):
        #Show case CDP for specific users for HCL tenant
        return self.tenant_access_control.get(self.tenant_id, {}).get('cdp_mask', False)
