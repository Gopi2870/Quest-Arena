# QuestArena Organization Portal

Implemented in `backend/app/api/v1/organizations.py`, `backend/app/api/v1/org_ext.py`, `backend/app/models/organization.py`, and `backend/app/models/org_ext.py`.

## Multi-Tenant Capabilities
- **Organizations & Membership**: Create organizations, invite/add members with roles, and scope private challenges to organization members.
- **Cohorts**: Group participants into cohorts (`organization_cohorts`, `cohort_members`) for structured bootcamps or hiring assessments.
- **Announcements**: Publish organization-wide announcements (`organization_announcements`) visible to members in `OrganizationsPage.tsx`.
- **Analytics**: Aggregate member participation, challenge completion, and score metrics for `ORGANIZATION_ADMIN` users.
