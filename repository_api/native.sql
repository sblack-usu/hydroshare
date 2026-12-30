CREATE EXTENSION hstore;
CREATE TABLE public.auth_group (
    id integer NOT NULL,
    name character varying(80) NOT NULL
);
CREATE TABLE public.auth_group_permissions (
    id integer NOT NULL,
    group_id integer NOT NULL,
    permission_id integer NOT NULL
);
CREATE TABLE public.auth_user (
    id integer NOT NULL,
    password character varying(128) NOT NULL,
    last_login timestamp with time zone,
    is_superuser boolean NOT NULL,
    username character varying(150) NOT NULL,
    first_name character varying(30) NOT NULL,
    last_name character varying(30) NOT NULL,
    email character varying(254) NOT NULL,
    is_staff boolean NOT NULL,
    is_active boolean NOT NULL,
    date_joined timestamp with time zone NOT NULL
);
CREATE TABLE public.auth_user_groups (
    id integer NOT NULL,
    user_id integer NOT NULL,
    group_id integer NOT NULL
);
CREATE TABLE public.hs_access_control_groupaccess (
    id integer NOT NULL,
    active boolean NOT NULL,
    discoverable boolean NOT NULL,
    public boolean NOT NULL,
    shareable boolean NOT NULL,
    group_id integer NOT NULL,
    date_created timestamp with time zone NOT NULL,
    description text NOT NULL,
    picture character varying(100),
    purpose text,
    auto_approve boolean NOT NULL,
    requires_explanation boolean NOT NULL
);
CREATE TABLE public.hs_access_control_groupmembershiprequest (
    id integer NOT NULL,
    date_requested timestamp with time zone NOT NULL,
    group_to_join_id integer NOT NULL,
    invitation_to_id integer,
    request_from_id integer NOT NULL,
    redeemed boolean NOT NULL,
    explanation text
);
CREATE TABLE public.hs_access_control_groupresourceprivilege (
    id integer NOT NULL,
    privilege integer NOT NULL,
    start timestamp with time zone NOT NULL,
    grantor_id integer NOT NULL,
    group_id integer NOT NULL,
    resource_id integer NOT NULL,
    exhibit boolean NOT NULL
);
CREATE TABLE public.hs_access_control_resourceaccess (
    id integer NOT NULL,
    active boolean NOT NULL,
    discoverable boolean NOT NULL,
    public boolean NOT NULL,
    shareable boolean NOT NULL,
    published boolean NOT NULL,
    immutable boolean NOT NULL,
    resource_id integer NOT NULL,
    require_download_agreement boolean NOT NULL,
    allow_private_sharing boolean NOT NULL
);
CREATE TABLE public.hs_access_control_usergroupprivilege (
    id integer NOT NULL,
    privilege integer NOT NULL,
    start timestamp with time zone NOT NULL,
    grantor_id integer NOT NULL,
    group_id integer NOT NULL,
    user_id integer NOT NULL
);
CREATE TABLE public.hs_access_control_userresourceprivilege (
    id integer NOT NULL,
    privilege integer NOT NULL,
    start timestamp with time zone NOT NULL,
    grantor_id integer NOT NULL,
    resource_id integer NOT NULL,
    user_id integer NOT NULL,
    exhibit boolean NOT NULL
);
CREATE TABLE public.hs_core_genericresource (
    page_ptr_id integer NOT NULL,
    comments_count integer NOT NULL,
    rating_count integer NOT NULL,
    rating_sum integer NOT NULL,
    rating_average double precision NOT NULL,
    content text NOT NULL,
    short_id character varying(32) NOT NULL,
    doi character varying(128) NOT NULL,
    object_id integer,
    content_type_id integer,
    creator_id integer NOT NULL,
    last_changed_by_id integer NOT NULL,
    user_id integer NOT NULL,
    resource_type character varying(50) NOT NULL,
    file_unpack_message text,
    file_unpack_status character varying(7),
    locked_time timestamp with time zone,
    extra_metadata public.hstore NOT NULL,
    resource_federation_path character varying(100) NOT NULL,
    extra_data public.hstore NOT NULL,
    download_count integer NOT NULL,
    view_count integer NOT NULL,
    CONSTRAINT hs_core_genericresource_download_count_check CHECK ((download_count >= 0)),
    CONSTRAINT hs_core_genericresource_object_id_check CHECK ((object_id >= 0)),
    CONSTRAINT hs_core_genericresource_view_count_check CHECK ((view_count >= 0))
);
CREATE TABLE public.pages_page (
    id integer NOT NULL,
    keywords_string character varying(500) NOT NULL,
    site_id integer NOT NULL,
    title character varying(500) NOT NULL,
    slug character varying(2000) NOT NULL,
    _meta_title character varying(500),
    description text NOT NULL,
    gen_description boolean NOT NULL,
    created timestamp with time zone,
    updated timestamp with time zone,
    status integer NOT NULL,
    publish_date timestamp with time zone,
    expiry_date timestamp with time zone,
    short_url character varying(200),
    in_sitemap boolean NOT NULL,
    _order integer,
    parent_id integer,
    in_menus character varying(100),
    titles character varying(1000),
    content_model character varying(50),
    login_required boolean NOT NULL
);
ALTER TABLE ONLY public.auth_group
    ADD CONSTRAINT auth_group_name_key UNIQUE (name);
ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissions_group_id_permission_id_key UNIQUE (group_id, permission_id);
ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissions_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.auth_group
    ADD CONSTRAINT auth_group_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.auth_user_groups
    ADD CONSTRAINT auth_user_groups_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.auth_user_groups
    ADD CONSTRAINT auth_user_groups_user_id_group_id_key UNIQUE (user_id, group_id);
ALTER TABLE ONLY public.auth_user
    ADD CONSTRAINT auth_user_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.auth_user
    ADD CONSTRAINT auth_user_username_key UNIQUE (username);
ALTER TABLE ONLY public.hs_access_control_groupaccess
    ADD CONSTRAINT hs_access_control_groupaccess_group_id_key UNIQUE (group_id);
ALTER TABLE ONLY public.hs_access_control_groupaccess
    ADD CONSTRAINT hs_access_control_groupaccess_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.hs_access_control_groupmembershiprequest
    ADD CONSTRAINT hs_access_control_groupmembershiprequest_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.hs_access_control_groupresourceprivilege
    ADD CONSTRAINT hs_access_control_groupresourcepr_group_id_51ccf8b056500a7_uniq UNIQUE (group_id, resource_id);
ALTER TABLE ONLY public.hs_access_control_groupresourceprivilege
    ADD CONSTRAINT hs_access_control_groupresourceprivilege_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.hs_access_control_resourceaccess
    ADD CONSTRAINT hs_access_control_resourceaccess_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.hs_access_control_resourceaccess
    ADD CONSTRAINT hs_access_control_resourceaccess_resource_id_key UNIQUE (resource_id);
ALTER TABLE ONLY public.hs_access_control_usergroupprivilege
    ADD CONSTRAINT hs_access_control_usergroupprivil_user_id_48a0f7a1b974b91b_uniq UNIQUE (user_id, group_id);
ALTER TABLE ONLY public.hs_access_control_usergroupprivilege
    ADD CONSTRAINT hs_access_control_usergroupprivilege_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.hs_access_control_userresourceprivilege
    ADD CONSTRAINT hs_access_control_userresourcepri_user_id_424814b34310c9d3_uniq UNIQUE (user_id, resource_id);
ALTER TABLE ONLY public.hs_access_control_userresourceprivilege
    ADD CONSTRAINT hs_access_control_userresourceprivilege_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.hs_core_genericresource
    ADD CONSTRAINT hs_core_genericresource_pkey PRIMARY KEY (page_ptr_id);
ALTER TABLE ONLY public.pages_page
    ADD CONSTRAINT pages_page_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.hs_access_control_userresourceprivilege
    ADD CONSTRAINT "D22dcb573d00d765370a2f5986bb9bec" FOREIGN KEY (resource_id) REFERENCES public.hs_core_genericresource(page_ptr_id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_access_control_groupresourceprivilege
    ADD CONSTRAINT a7a04a83e3272ec48b241a40cc3fe88d FOREIGN KEY (resource_id) REFERENCES public.hs_core_genericresource(page_ptr_id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissio_group_id_689710a9a73b7457_fk_auth_group_id FOREIGN KEY (group_id) REFERENCES public.auth_group(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.auth_user_groups
    ADD CONSTRAINT auth_user_groups_group_id_33ac548dcf5f8e37_fk_auth_group_id FOREIGN KEY (group_id) REFERENCES public.auth_group(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.auth_user_groups
    ADD CONSTRAINT auth_user_groups_user_id_4b5ed4ffdb8fd9b0_fk_auth_user_id FOREIGN KEY (user_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_access_control_resourceaccess
    ADD CONSTRAINT b63b96a572d7b3efb2f8fb476540a554 FOREIGN KEY (resource_id) REFERENCES public.hs_core_genericresource(page_ptr_id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_access_control_groupmembershiprequest
    ADD CONSTRAINT hs_access_co_group_to_join_id_5cf445aa01ee1f48_fk_auth_group_id FOREIGN KEY (group_to_join_id) REFERENCES public.auth_group(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_access_control_groupmembershiprequest
    ADD CONSTRAINT hs_access_con_invitation_to_id_5cdd6acd6d11df75_fk_auth_user_id FOREIGN KEY (invitation_to_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_access_control_groupmembershiprequest
    ADD CONSTRAINT hs_access_cont_request_from_id_3447b6ef4a91ce7d_fk_auth_user_id FOREIGN KEY (request_from_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_access_control_groupresourceprivilege
    ADD CONSTRAINT hs_access_control_g_grantor_id_1e68e0395847f2b3_fk_auth_user_id FOREIGN KEY (grantor_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_access_control_groupaccess
    ADD CONSTRAINT hs_access_control_gr_group_id_1bd0754af26faaf7_fk_auth_group_id FOREIGN KEY (group_id) REFERENCES public.auth_group(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_access_control_groupresourceprivilege
    ADD CONSTRAINT hs_access_control_gr_group_id_3d9dbfade29a5ab5_fk_auth_group_id FOREIGN KEY (group_id) REFERENCES public.auth_group(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_access_control_userresourceprivilege
    ADD CONSTRAINT hs_access_control_u_grantor_id_4701883fe2eecd92_fk_auth_user_id FOREIGN KEY (grantor_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_access_control_usergroupprivilege
    ADD CONSTRAINT hs_access_control_u_grantor_id_742a65bf460606de_fk_auth_user_id FOREIGN KEY (grantor_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_access_control_usergroupprivilege
    ADD CONSTRAINT hs_access_control_us_group_id_7a23b411f5887d80_fk_auth_group_id FOREIGN KEY (group_id) REFERENCES public.auth_group(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_access_control_userresourceprivilege
    ADD CONSTRAINT hs_access_control_user_user_id_5009f3b148778457_fk_auth_user_id FOREIGN KEY (user_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_access_control_usergroupprivilege
    ADD CONSTRAINT hs_access_control_userg_user_id_d8086f326b13647_fk_auth_user_id FOREIGN KEY (user_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_core_genericresource
    ADD CONSTRAINT hs_core_baseresourc_creator_id_306123f66b8ed448_fk_auth_user_id FOREIGN KEY (creator_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_core_genericresource
    ADD CONSTRAINT hs_core_baseresource_user_id_38abc1be206c7b0a_fk_auth_user_id FOREIGN KEY (user_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_core_genericresource
    ADD CONSTRAINT hs_core_genericre_page_ptr_id_61d7ef1ac505649e_fk_pages_page_id FOREIGN KEY (page_ptr_id) REFERENCES public.pages_page(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.hs_core_genericresource
    ADD CONSTRAINT hs_core_genericresou_last_changed_by_id_f9ce5919_fk_auth_user FOREIGN KEY (last_changed_by_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE ONLY public.pages_page
    ADD CONSTRAINT pages_page_parent_id_fkey FOREIGN KEY (parent_id) REFERENCES public.pages_page(id) DEFERRABLE INITIALLY DEFERRED;
CREATE SEQUENCE public.auth_group_id_seq AS integer OWNED BY public.auth_group.id;
ALTER TABLE ONLY public.auth_group ALTER COLUMN id SET DEFAULT nextval('public.auth_group_id_seq'::regclass);
CREATE SEQUENCE public.auth_group_permissions_id_seq AS integer OWNED BY public.auth_group_permissions.id;
ALTER TABLE ONLY public.auth_group_permissions ALTER COLUMN id SET DEFAULT nextval('public.auth_group_permissions_id_seq'::regclass);
CREATE SEQUENCE public.auth_user_id_seq AS integer OWNED BY public.auth_user.id;
ALTER TABLE ONLY public.auth_user ALTER COLUMN id SET DEFAULT nextval('public.auth_user_id_seq'::regclass);
CREATE SEQUENCE public.auth_user_groups_id_seq AS integer OWNED BY public.auth_user_groups.id;
ALTER TABLE ONLY public.auth_user_groups ALTER COLUMN id SET DEFAULT nextval('public.auth_user_groups_id_seq'::regclass);
CREATE SEQUENCE public.hs_access_control_groupaccess_id_seq AS integer OWNED BY public.hs_access_control_groupaccess.id;
ALTER TABLE ONLY public.hs_access_control_groupaccess ALTER COLUMN id SET DEFAULT nextval('public.hs_access_control_groupaccess_id_seq'::regclass);
CREATE SEQUENCE public.hs_access_control_groupmembershiprequest_id_seq AS integer OWNED BY public.hs_access_control_groupmembershiprequest.id;
ALTER TABLE ONLY public.hs_access_control_groupmembershiprequest ALTER COLUMN id SET DEFAULT nextval('public.hs_access_control_groupmembershiprequest_id_seq'::regclass);
CREATE SEQUENCE public.hs_access_control_groupresourceprivilege_id_seq AS integer OWNED BY public.hs_access_control_groupresourceprivilege.id;
ALTER TABLE ONLY public.hs_access_control_groupresourceprivilege ALTER COLUMN id SET DEFAULT nextval('public.hs_access_control_groupresourceprivilege_id_seq'::regclass);
CREATE SEQUENCE public.hs_access_control_resourceaccess_id_seq AS integer OWNED BY public.hs_access_control_resourceaccess.id;
ALTER TABLE ONLY public.hs_access_control_resourceaccess ALTER COLUMN id SET DEFAULT nextval('public.hs_access_control_resourceaccess_id_seq'::regclass);
CREATE SEQUENCE public.hs_access_control_usergroupprivilege_id_seq AS integer OWNED BY public.hs_access_control_usergroupprivilege.id;
ALTER TABLE ONLY public.hs_access_control_usergroupprivilege ALTER COLUMN id SET DEFAULT nextval('public.hs_access_control_usergroupprivilege_id_seq'::regclass);
CREATE SEQUENCE public.hs_access_control_userresourceprivilege_id_seq AS integer OWNED BY public.hs_access_control_userresourceprivilege.id;
ALTER TABLE ONLY public.hs_access_control_userresourceprivilege ALTER COLUMN id SET DEFAULT nextval('public.hs_access_control_userresourceprivilege_id_seq'::regclass);
CREATE SEQUENCE public.pages_page_id_seq AS integer OWNED BY public.pages_page.id;
ALTER TABLE ONLY public.pages_page ALTER COLUMN id SET DEFAULT nextval('public.pages_page_id_seq'::regclass);
CREATE INDEX auth_group_name_253ae2a6331666e8_like ON public.auth_group USING btree (name varchar_pattern_ops);
CREATE INDEX auth_group_permissions_0e939a4f ON public.auth_group_permissions USING btree (group_id);
CREATE INDEX auth_group_permissions_8373b171 ON public.auth_group_permissions USING btree (permission_id);
CREATE INDEX auth_user_groups_0e939a4f ON public.auth_user_groups USING btree (group_id);
CREATE INDEX auth_user_groups_e8701ad4 ON public.auth_user_groups USING btree (user_id);
CREATE INDEX auth_user_username_51b3b110094b8aae_like ON public.auth_user USING btree (username varchar_pattern_ops);
CREATE INDEX hs_access_control_groupmembershiprequest_0c4f5cd1 ON public.hs_access_control_groupmembershiprequest USING btree (request_from_id);
CREATE INDEX hs_access_control_groupmembershiprequest_4561f31b ON public.hs_access_control_groupmembershiprequest USING btree (group_to_join_id);
CREATE INDEX hs_access_control_groupmembershiprequest_a3f20815 ON public.hs_access_control_groupmembershiprequest USING btree (invitation_to_id);
CREATE INDEX hs_access_control_groupresourceprivilege_82c60f9f ON public.hs_access_control_groupresourceprivilege USING btree (resource_id);
CREATE INDEX hs_access_control_groupresourceprivilege_9e767b7c ON public.hs_access_control_groupresourceprivilege USING btree (grantor_id);
CREATE INDEX hs_access_control_groupresourceprivilege_dc2a4728 ON public.hs_access_control_groupresourceprivilege USING btree (group_id);
CREATE INDEX hs_access_control_usergroupprivilege_80b9f3ef ON public.hs_access_control_usergroupprivilege USING btree (user_id);
CREATE INDEX hs_access_control_usergroupprivilege_9e767b7c ON public.hs_access_control_usergroupprivilege USING btree (grantor_id);
CREATE INDEX hs_access_control_usergroupprivilege_dc2a4728 ON public.hs_access_control_usergroupprivilege USING btree (group_id);
CREATE INDEX hs_access_control_userresourceprivilege_80b9f3ef ON public.hs_access_control_userresourceprivilege USING btree (user_id);
CREATE INDEX hs_access_control_userresourceprivilege_82c60f9f ON public.hs_access_control_userresourceprivilege USING btree (resource_id);
CREATE INDEX hs_access_control_userresourceprivilege_9e767b7c ON public.hs_access_control_userresourceprivilege USING btree (grantor_id);
CREATE INDEX hs_core_genericresource_3700153c ON public.hs_core_genericresource USING btree (creator_id);
CREATE INDEX hs_core_genericresource_417f1b1c ON public.hs_core_genericresource USING btree (content_type_id);
CREATE INDEX hs_core_genericresource_44cc026e ON public.hs_core_genericresource USING btree (doi);
CREATE INDEX hs_core_genericresource_6e3c2cc2 ON public.hs_core_genericresource USING btree (last_changed_by_id);
CREATE INDEX hs_core_genericresource_7258c37c ON public.hs_core_genericresource USING btree (short_id);
CREATE INDEX hs_core_genericresource_doi_1fd041a54c9b75f0_like ON public.hs_core_genericresource USING btree (doi varchar_pattern_ops);
CREATE INDEX hs_core_genericresource_e8701ad4 ON public.hs_core_genericresource USING btree (user_id);
CREATE INDEX hs_core_genericresource_short_id_1ccf03b27239c9d9_like ON public.hs_core_genericresource USING btree (short_id varchar_pattern_ops);
CREATE INDEX pages_page_parent_id ON public.pages_page USING btree (parent_id);
CREATE INDEX pages_page_publish_date_4b581dded15f4cdf_uniq ON public.pages_page USING btree (publish_date);
CREATE INDEX pages_page_site_id ON public.pages_page USING btree (site_id);
