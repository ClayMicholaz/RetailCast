--
-- PostgreSQL database dump
--

\restrict Dpz1alWGN4m492nkHemiWmvze9Xu1pIQ6dDLaLDVffqrYydBsdJrgxciqHYcdkm

-- Dumped from database version 16.16
-- Dumped by pg_dump version 16.16

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: predictions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.predictions (
    id integer NOT NULL,
    store_id smallint NOT NULL,
    week_date date NOT NULL,
    holiday_flag boolean NOT NULL,
    temperature numeric(6,2),
    fuel_price numeric(6,3),
    cpi numeric(8,3),
    unemployment numeric(6,3),
    predicted_sales numeric(14,2) NOT NULL,
    lower_bound numeric(14,2),
    upper_bound numeric(14,2),
    store_avg_sales numeric(14,2),
    demand_level character varying(10) NOT NULL,
    model_name character varying(50),
    model_version character varying(30),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT predictions_demand_level_check CHECK (((demand_level)::text = ANY ((ARRAY['Rendah'::character varying, 'Sedang'::character varying, 'Tinggi'::character varying])::text[]))),
    CONSTRAINT predictions_store_id_check CHECK (((store_id >= 1) AND (store_id <= 45)))
);


--
-- Name: predictions_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.predictions_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: predictions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.predictions_id_seq OWNED BY public.predictions.id;


--
-- Name: predictions id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.predictions ALTER COLUMN id SET DEFAULT nextval('public.predictions_id_seq'::regclass);


--
-- Data for Name: predictions; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.predictions VALUES (1, 1, '2012-10-26', false, 69.16, 3.506, 223.444, 6.573, 1488173.81, 1389891.65, 1586455.98, 1551089.39, 'Sedang', 'LightGBM', 'demo-20261203090432', '2026-12-03 09:42:32.475791+00');
INSERT INTO public.predictions VALUES (2, 6, '2012-10-26', false, 72.34, 3.506, 225.069, 5.329, 1554445.08, 1456162.92, 1652727.25, 1567975.04, 'Sedang', 'LightGBM', 'demo-20261203090432', '2026-12-03 09:42:32.49916+00');
INSERT INTO public.predictions VALUES (3, 11, '2012-10-26', false, 74.26, 3.506, 226.987, 6.034, 1291062.27, 1192780.10, 1389344.43, 1360421.90, 'Sedang', 'LightGBM', 'demo-20261203090432', '2026-12-03 09:42:32.526036+00');
INSERT INTO public.predictions VALUES (4, 16, '2012-10-26', false, 40.99, 3.686, 199.220, 5.847, 497806.80, 399524.64, 596088.96, 518010.02, 'Sedang', 'LightGBM', 'demo-20261203090432', '2026-12-03 09:42:32.550116+00');
INSERT INTO public.predictions VALUES (5, 21, '2012-10-26', false, 70.50, 3.506, 223.078, 6.170, 770232.56, 671950.40, 868514.73, 771370.67, 'Tinggi', 'LightGBM', 'demo-20261203090432', '2026-12-03 09:42:32.573163+00');
INSERT INTO public.predictions VALUES (6, 26, '2012-10-26', false, 46.95, 3.917, 138.728, 7.138, 959842.44, 861560.27, 1058124.60, 996735.56, 'Sedang', 'LightGBM', 'demo-20261203090432', '2026-12-03 09:42:32.596138+00');
INSERT INTO public.predictions VALUES (7, 31, '2012-10-26', false, 70.50, 3.506, 223.078, 6.170, 1331504.10, 1233221.94, 1429786.27, 1399584.92, 'Rendah', 'LightGBM', 'demo-20261203090432', '2026-12-03 09:42:32.621532+00');
INSERT INTO public.predictions VALUES (8, 36, '2012-10-26', false, 74.39, 3.494, 222.114, 6.228, 313040.31, 214758.15, 411322.48, 391423.98, 'Rendah', 'LightGBM', 'demo-20261203090432', '2026-12-03 09:42:32.645483+00');
INSERT INTO public.predictions VALUES (9, 41, '2012-10-26', false, 41.80, 3.686, 199.220, 6.195, 1149129.30, 1050847.13, 1247411.46, 1242069.62, 'Rendah', 'LightGBM', 'demo-20261203090432', '2026-12-03 09:42:32.669664+00');


--
-- Name: predictions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.predictions_id_seq', 9, true);


--
-- Name: predictions predictions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.predictions
    ADD CONSTRAINT predictions_pkey PRIMARY KEY (id);


--
-- Name: ix_predictions_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_predictions_created_at ON public.predictions USING btree (created_at);


--
-- Name: ix_predictions_store_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_predictions_store_id ON public.predictions USING btree (store_id);


--
-- PostgreSQL database dump complete
--

\unrestrict Dpz1alWGN4m492nkHemiWmvze9Xu1pIQ6dDLaLDVffqrYydBsdJrgxciqHYcdkm

