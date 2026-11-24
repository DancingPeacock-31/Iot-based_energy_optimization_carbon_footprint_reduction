--
-- PostgreSQL database dump
--


-- Dumped from database version 16.15 (Homebrew)
-- Dumped by pg_dump version 18.6

-- Started on 2026-10-21 05:29:28 IST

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
-- TOC entry 230 (class 1259 OID 16508)
-- Name: anomaly_results; Type: TABLE; Schema: public; Owner: shubhamgupta
--

CREATE TABLE public.anomaly_results (
    anomaly_id bigint NOT NULL,
    reading_id bigint,
    model_run_id bigint,
    anomaly_score double precision,
    is_anomaly boolean NOT NULL,
    severity text,
    explanation text,
    detected_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT anomaly_results_severity_check CHECK (((severity IS NULL) OR (severity = ANY (ARRAY['low'::text, 'medium'::text, 'high'::text, 'critical'::text]))))
);



--
-- TOC entry 229 (class 1259 OID 16507)
-- Name: anomaly_results_anomaly_id_seq; Type: SEQUENCE; Schema: public; Owner: shubhamgupta
--

ALTER TABLE public.anomaly_results ALTER COLUMN anomaly_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.anomaly_results_anomaly_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- TOC entry 232 (class 1259 OID 16528)
-- Name: carbon_emissions; Type: TABLE; Schema: public; Owner: shubhamgupta
--

CREATE TABLE public.carbon_emissions (
    emission_id bigint NOT NULL,
    reading_id bigint,
    carbon_factor_id bigint,
    energy_kwh double precision NOT NULL,
    factor_kg_co2e_per_kwh double precision NOT NULL,
    emissions_kg_co2e double precision NOT NULL,
    calculation_method text DEFAULT 'factor_based'::text NOT NULL,
    calculated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT carbon_emissions_emissions_kg_co2e_check CHECK ((emissions_kg_co2e >= (0)::double precision)),
    CONSTRAINT carbon_emissions_energy_kwh_check CHECK ((energy_kwh >= (0)::double precision)),
    CONSTRAINT carbon_emissions_factor_kg_co2e_per_kwh_check CHECK ((factor_kg_co2e_per_kwh >= (0)::double precision))
);



--
-- TOC entry 231 (class 1259 OID 16527)
-- Name: carbon_emissions_emission_id_seq; Type: SEQUENCE; Schema: public; Owner: shubhamgupta
--

ALTER TABLE public.carbon_emissions ALTER COLUMN emission_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.carbon_emissions_emission_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- TOC entry 228 (class 1259 OID 16492)
-- Name: carbon_factors; Type: TABLE; Schema: public; Owner: shubhamgupta
--

CREATE TABLE public.carbon_factors (
    carbon_factor_id bigint NOT NULL,
    region text NOT NULL,
    factor_kg_co2e_per_kwh double precision NOT NULL,
    source_name text NOT NULL,
    source_url text,
    reference_year integer NOT NULL,
    valid_from date,
    valid_to date,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT carbon_factors_check CHECK (((valid_to IS NULL) OR (valid_from IS NULL) OR (valid_to >= valid_from))),
    CONSTRAINT carbon_factors_factor_kg_co2e_per_kwh_check CHECK ((factor_kg_co2e_per_kwh >= (0)::double precision))
);



--
-- TOC entry 227 (class 1259 OID 16491)
-- Name: carbon_factors_carbon_factor_id_seq; Type: SEQUENCE; Schema: public; Owner: shubhamgupta
--

ALTER TABLE public.carbon_factors ALTER COLUMN carbon_factor_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.carbon_factors_carbon_factor_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- TOC entry 216 (class 1259 OID 16388)
-- Name: datasets; Type: TABLE; Schema: public; Owner: shubhamgupta
--

CREATE TABLE public.datasets (
    dataset_id bigint NOT NULL,
    name text NOT NULL,
    source_url text,
    source_organization text,
    license_name text,
    data_type text NOT NULL,
    file_path text,
    description text,
    downloaded_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT datasets_data_type_check CHECK ((data_type = ANY (ARRAY['public'::text, 'iot'::text, 'synthetic'::text])))
);



--
-- TOC entry 215 (class 1259 OID 16387)
-- Name: datasets_dataset_id_seq; Type: SEQUENCE; Schema: public; Owner: shubhamgupta
--

ALTER TABLE public.datasets ALTER COLUMN dataset_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.datasets_dataset_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- TOC entry 218 (class 1259 OID 16398)
-- Name: devices; Type: TABLE; Schema: public; Owner: shubhamgupta
--

CREATE TABLE public.devices (
    device_id bigint NOT NULL,
    device_name text NOT NULL,
    device_type text NOT NULL,
    data_source text NOT NULL,
    location_label text,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT devices_data_source_check CHECK ((data_source = ANY (ARRAY['iot'::text, 'synthetic'::text, 'public'::text])))
);



--
-- TOC entry 217 (class 1259 OID 16397)
-- Name: devices_device_id_seq; Type: SEQUENCE; Schema: public; Owner: shubhamgupta
--

ALTER TABLE public.devices ALTER COLUMN device_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.devices_device_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- TOC entry 220 (class 1259 OID 16409)
-- Name: experiments; Type: TABLE; Schema: public; Owner: shubhamgupta
--

CREATE TABLE public.experiments (
    experiment_id bigint NOT NULL,
    experiment_name text NOT NULL,
    description text,
    scenario_label text,
    data_source text NOT NULL,
    started_at timestamp with time zone,
    ended_at timestamp with time zone,
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT experiments_check CHECK (((ended_at IS NULL) OR (started_at IS NULL) OR (ended_at >= started_at))),
    CONSTRAINT experiments_data_source_check CHECK ((data_source = ANY (ARRAY['iot'::text, 'synthetic'::text, 'public'::text])))
);



--
-- TOC entry 219 (class 1259 OID 16408)
-- Name: experiments_experiment_id_seq; Type: SEQUENCE; Schema: public; Owner: shubhamgupta
--

ALTER TABLE public.experiments ALTER COLUMN experiment_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.experiments_experiment_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- TOC entry 224 (class 1259 OID 16453)
-- Name: model_runs; Type: TABLE; Schema: public; Owner: shubhamgupta
--

CREATE TABLE public.model_runs (
    model_run_id bigint NOT NULL,
    model_name text NOT NULL,
    model_type text NOT NULL,
    model_version text,
    dataset_id bigint,
    target_variable text,
    feature_names jsonb,
    parameters jsonb,
    metrics jsonb,
    model_file_path text,
    training_started_at timestamp with time zone,
    training_completed_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);



--
-- TOC entry 223 (class 1259 OID 16452)
-- Name: model_runs_model_run_id_seq; Type: SEQUENCE; Schema: public; Owner: shubhamgupta
--

ALTER TABLE public.model_runs ALTER COLUMN model_run_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.model_runs_model_run_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- TOC entry 234 (class 1259 OID 16551)
-- Name: optimization_recommendations; Type: TABLE; Schema: public; Owner: shubhamgupta
--

CREATE TABLE public.optimization_recommendations (
    recommendation_id bigint NOT NULL,
    experiment_id bigint,
    device_id bigint,
    reading_id bigint,
    recommendation_type text NOT NULL,
    title text NOT NULL,
    description text NOT NULL,
    estimated_energy_saving_kwh double precision,
    estimated_cost_saving double precision,
    estimated_emissions_reduction_kg double precision,
    status text DEFAULT 'proposed'::text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT optimization_recommendations_estimated_cost_saving_check CHECK (((estimated_cost_saving IS NULL) OR (estimated_cost_saving >= (0)::double precision))),
    CONSTRAINT optimization_recommendations_estimated_emissions_reductio_check CHECK (((estimated_emissions_reduction_kg IS NULL) OR (estimated_emissions_reduction_kg >= (0)::double precision))),
    CONSTRAINT optimization_recommendations_estimated_energy_saving_kwh_check CHECK (((estimated_energy_saving_kwh IS NULL) OR (estimated_energy_saving_kwh >= (0)::double precision))),
    CONSTRAINT optimization_recommendations_status_check CHECK ((status = ANY (ARRAY['proposed'::text, 'approved'::text, 'rejected'::text, 'implemented'::text, 'evaluated'::text])))
);



--
-- TOC entry 233 (class 1259 OID 16550)
-- Name: optimization_recommendations_recommendation_id_seq; Type: SEQUENCE; Schema: public; Owner: shubhamgupta
--

ALTER TABLE public.optimization_recommendations ALTER COLUMN recommendation_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.optimization_recommendations_recommendation_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- TOC entry 226 (class 1259 OID 16467)
-- Name: predictions; Type: TABLE; Schema: public; Owner: shubhamgupta
--

CREATE TABLE public.predictions (
    prediction_id bigint NOT NULL,
    model_run_id bigint NOT NULL,
    reading_id bigint,
    experiment_id bigint,
    predicted_at timestamp with time zone DEFAULT now() NOT NULL,
    target_variable text NOT NULL,
    predicted_value double precision,
    actual_value double precision,
    predicted_label text,
    confidence double precision,
    CONSTRAINT predictions_confidence_check CHECK (((confidence IS NULL) OR ((confidence >= (0)::double precision) AND (confidence <= (1)::double precision))))
);



--
-- TOC entry 225 (class 1259 OID 16466)
-- Name: predictions_prediction_id_seq; Type: SEQUENCE; Schema: public; Owner: shubhamgupta
--

ALTER TABLE public.predictions ALTER COLUMN prediction_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.predictions_prediction_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- TOC entry 222 (class 1259 OID 16420)
-- Name: sensor_readings; Type: TABLE; Schema: public; Owner: shubhamgupta
--

CREATE TABLE public.sensor_readings (
    reading_id bigint NOT NULL,
    dataset_id bigint,
    device_id bigint,
    experiment_id bigint,
    recorded_at timestamp with time zone NOT NULL,
    data_source text NOT NULL,
    voltage_v double precision,
    current_a double precision,
    power_w double precision,
    energy_wh double precision,
    temperature_c double precision,
    humidity_pct double precision,
    pressure_hpa double precision,
    light_lux double precision,
    occupancy boolean,
    fan_pwm_pct double precision,
    led_level_pct double precision,
    motor_state boolean,
    original_record jsonb,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT sensor_readings_current_a_check CHECK (((current_a IS NULL) OR (current_a >= (0)::double precision))),
    CONSTRAINT sensor_readings_data_source_check CHECK ((data_source = ANY (ARRAY['public'::text, 'iot'::text, 'synthetic'::text]))),
    CONSTRAINT sensor_readings_energy_wh_check CHECK (((energy_wh IS NULL) OR (energy_wh >= (0)::double precision))),
    CONSTRAINT sensor_readings_fan_pwm_pct_check CHECK (((fan_pwm_pct IS NULL) OR ((fan_pwm_pct >= (0)::double precision) AND (fan_pwm_pct <= (100)::double precision)))),
    CONSTRAINT sensor_readings_humidity_pct_check CHECK (((humidity_pct IS NULL) OR ((humidity_pct >= (0)::double precision) AND (humidity_pct <= (100)::double precision)))),
    CONSTRAINT sensor_readings_led_level_pct_check CHECK (((led_level_pct IS NULL) OR ((led_level_pct >= (0)::double precision) AND (led_level_pct <= (100)::double precision)))),
    CONSTRAINT sensor_readings_light_lux_check CHECK (((light_lux IS NULL) OR (light_lux >= (0)::double precision))),
    CONSTRAINT sensor_readings_power_w_check CHECK (((power_w IS NULL) OR (power_w >= (0)::double precision))),
    CONSTRAINT sensor_readings_voltage_v_check CHECK (((voltage_v IS NULL) OR (voltage_v >= (0)::double precision)))
);



--
-- TOC entry 221 (class 1259 OID 16419)
-- Name: sensor_readings_reading_id_seq; Type: SEQUENCE; Schema: public; Owner: shubhamgupta
--

ALTER TABLE public.sensor_readings ALTER COLUMN reading_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.sensor_readings_reading_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- TOC entry 235 (class 1259 OID 16586)
-- Name: v_daily_energy_summary; Type: VIEW; Schema: public; Owner: shubhamgupta
--

CREATE VIEW public.v_daily_energy_summary AS
 SELECT date_trunc('day'::text, recorded_at) AS day,
    data_source,
    count(*) AS reading_count,
    count(energy_wh) AS readings_with_energy,
    avg(power_w) AS average_power_w,
    max(power_w) AS maximum_power_w,
    avg(temperature_c) AS average_temperature_c,
    avg(humidity_pct) AS average_humidity_pct
   FROM public.sensor_readings
  GROUP BY (date_trunc('day'::text, recorded_at)), data_source;



--
-- TOC entry 236 (class 1259 OID 16591)
-- Name: v_model_run_overview; Type: VIEW; Schema: public; Owner: shubhamgupta
--

CREATE VIEW public.v_model_run_overview AS
 SELECT mr.model_run_id,
    mr.model_name,
    mr.model_type,
    mr.model_version,
    mr.target_variable,
    mr.training_started_at,
    mr.training_completed_at,
    mr.dataset_id,
    count(p.prediction_id) AS prediction_count
   FROM (public.model_runs mr
     LEFT JOIN public.predictions p ON ((p.model_run_id = mr.model_run_id)))
  GROUP BY mr.model_run_id, mr.model_name, mr.model_type, mr.model_version, mr.target_variable, mr.training_started_at, mr.training_completed_at, mr.dataset_id;



--
-- TOC entry 3784 (class 2606 OID 16516)
-- Name: anomaly_results anomaly_results_pkey; Type: CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.anomaly_results
    ADD CONSTRAINT anomaly_results_pkey PRIMARY KEY (anomaly_id);


--
-- TOC entry 3788 (class 2606 OID 16539)
-- Name: carbon_emissions carbon_emissions_pkey; Type: CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.carbon_emissions
    ADD CONSTRAINT carbon_emissions_pkey PRIMARY KEY (emission_id);


--
-- TOC entry 3782 (class 2606 OID 16501)
-- Name: carbon_factors carbon_factors_pkey; Type: CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.carbon_factors
    ADD CONSTRAINT carbon_factors_pkey PRIMARY KEY (carbon_factor_id);


--
-- TOC entry 3765 (class 2606 OID 16396)
-- Name: datasets datasets_pkey; Type: CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.datasets
    ADD CONSTRAINT datasets_pkey PRIMARY KEY (dataset_id);


--
-- TOC entry 3767 (class 2606 OID 16407)
-- Name: devices devices_pkey; Type: CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.devices
    ADD CONSTRAINT devices_pkey PRIMARY KEY (device_id);


--
-- TOC entry 3769 (class 2606 OID 16418)
-- Name: experiments experiments_pkey; Type: CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.experiments
    ADD CONSTRAINT experiments_pkey PRIMARY KEY (experiment_id);


--
-- TOC entry 3777 (class 2606 OID 16460)
-- Name: model_runs model_runs_pkey; Type: CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.model_runs
    ADD CONSTRAINT model_runs_pkey PRIMARY KEY (model_run_id);


--
-- TOC entry 3794 (class 2606 OID 16564)
-- Name: optimization_recommendations optimization_recommendations_pkey; Type: CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.optimization_recommendations
    ADD CONSTRAINT optimization_recommendations_pkey PRIMARY KEY (recommendation_id);


--
-- TOC entry 3780 (class 2606 OID 16475)
-- Name: predictions predictions_pkey; Type: CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.predictions
    ADD CONSTRAINT predictions_pkey PRIMARY KEY (prediction_id);


--
-- TOC entry 3775 (class 2606 OID 16436)
-- Name: sensor_readings sensor_readings_pkey; Type: CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.sensor_readings
    ADD CONSTRAINT sensor_readings_pkey PRIMARY KEY (reading_id);


--
-- TOC entry 3785 (class 1259 OID 16581)
-- Name: idx_anomaly_detected_at; Type: INDEX; Schema: public; Owner: shubhamgupta
--

CREATE INDEX idx_anomaly_detected_at ON public.anomaly_results USING btree (detected_at);


--
-- TOC entry 3786 (class 1259 OID 16580)
-- Name: idx_anomaly_reading; Type: INDEX; Schema: public; Owner: shubhamgupta
--

CREATE INDEX idx_anomaly_reading ON public.anomaly_results USING btree (reading_id);


--
-- TOC entry 3789 (class 1259 OID 16583)
-- Name: idx_emissions_calculated_at; Type: INDEX; Schema: public; Owner: shubhamgupta
--

CREATE INDEX idx_emissions_calculated_at ON public.carbon_emissions USING btree (calculated_at);


--
-- TOC entry 3790 (class 1259 OID 16582)
-- Name: idx_emissions_reading; Type: INDEX; Schema: public; Owner: shubhamgupta
--

CREATE INDEX idx_emissions_reading ON public.carbon_emissions USING btree (reading_id);


--
-- TOC entry 3770 (class 1259 OID 16506)
-- Name: idx_experiments_scenario; Type: INDEX; Schema: public; Owner: shubhamgupta
--

CREATE INDEX idx_experiments_scenario ON public.experiments USING btree (scenario_label);


--
-- TOC entry 3778 (class 1259 OID 16505)
-- Name: idx_predictions_model_time; Type: INDEX; Schema: public; Owner: shubhamgupta
--

CREATE INDEX idx_predictions_model_time ON public.predictions USING btree (model_run_id, predicted_at);


--
-- TOC entry 3771 (class 1259 OID 16504)
-- Name: idx_readings_dataset_time; Type: INDEX; Schema: public; Owner: shubhamgupta
--

CREATE INDEX idx_readings_dataset_time ON public.sensor_readings USING btree (dataset_id, recorded_at);


--
-- TOC entry 3772 (class 1259 OID 16502)
-- Name: idx_readings_recorded_at; Type: INDEX; Schema: public; Owner: shubhamgupta
--

CREATE INDEX idx_readings_recorded_at ON public.sensor_readings USING btree (recorded_at);


--
-- TOC entry 3773 (class 1259 OID 16503)
-- Name: idx_readings_source_time; Type: INDEX; Schema: public; Owner: shubhamgupta
--

CREATE INDEX idx_readings_source_time ON public.sensor_readings USING btree (data_source, recorded_at);


--
-- TOC entry 3791 (class 1259 OID 16585)
-- Name: idx_recommendations_device; Type: INDEX; Schema: public; Owner: shubhamgupta
--

CREATE INDEX idx_recommendations_device ON public.optimization_recommendations USING btree (device_id);


--
-- TOC entry 3792 (class 1259 OID 16584)
-- Name: idx_recommendations_status; Type: INDEX; Schema: public; Owner: shubhamgupta
--

CREATE INDEX idx_recommendations_status ON public.optimization_recommendations USING btree (status);


--
-- TOC entry 3802 (class 2606 OID 16522)
-- Name: anomaly_results anomaly_results_model_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.anomaly_results
    ADD CONSTRAINT anomaly_results_model_run_id_fkey FOREIGN KEY (model_run_id) REFERENCES public.model_runs(model_run_id) ON DELETE SET NULL;


--
-- TOC entry 3803 (class 2606 OID 16517)
-- Name: anomaly_results anomaly_results_reading_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.anomaly_results
    ADD CONSTRAINT anomaly_results_reading_id_fkey FOREIGN KEY (reading_id) REFERENCES public.sensor_readings(reading_id) ON DELETE SET NULL;


--
-- TOC entry 3804 (class 2606 OID 16545)
-- Name: carbon_emissions carbon_emissions_carbon_factor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.carbon_emissions
    ADD CONSTRAINT carbon_emissions_carbon_factor_id_fkey FOREIGN KEY (carbon_factor_id) REFERENCES public.carbon_factors(carbon_factor_id) ON DELETE RESTRICT;


--
-- TOC entry 3805 (class 2606 OID 16540)
-- Name: carbon_emissions carbon_emissions_reading_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.carbon_emissions
    ADD CONSTRAINT carbon_emissions_reading_id_fkey FOREIGN KEY (reading_id) REFERENCES public.sensor_readings(reading_id) ON DELETE SET NULL;


--
-- TOC entry 3798 (class 2606 OID 16461)
-- Name: model_runs model_runs_dataset_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.model_runs
    ADD CONSTRAINT model_runs_dataset_id_fkey FOREIGN KEY (dataset_id) REFERENCES public.datasets(dataset_id);


--
-- TOC entry 3806 (class 2606 OID 16570)
-- Name: optimization_recommendations optimization_recommendations_device_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.optimization_recommendations
    ADD CONSTRAINT optimization_recommendations_device_id_fkey FOREIGN KEY (device_id) REFERENCES public.devices(device_id) ON DELETE SET NULL;


--
-- TOC entry 3807 (class 2606 OID 16565)
-- Name: optimization_recommendations optimization_recommendations_experiment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.optimization_recommendations
    ADD CONSTRAINT optimization_recommendations_experiment_id_fkey FOREIGN KEY (experiment_id) REFERENCES public.experiments(experiment_id) ON DELETE SET NULL;


--
-- TOC entry 3808 (class 2606 OID 16575)
-- Name: optimization_recommendations optimization_recommendations_reading_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.optimization_recommendations
    ADD CONSTRAINT optimization_recommendations_reading_id_fkey FOREIGN KEY (reading_id) REFERENCES public.sensor_readings(reading_id) ON DELETE SET NULL;


--
-- TOC entry 3799 (class 2606 OID 16486)
-- Name: predictions predictions_experiment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.predictions
    ADD CONSTRAINT predictions_experiment_id_fkey FOREIGN KEY (experiment_id) REFERENCES public.experiments(experiment_id);


--
-- TOC entry 3800 (class 2606 OID 16476)
-- Name: predictions predictions_model_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.predictions
    ADD CONSTRAINT predictions_model_run_id_fkey FOREIGN KEY (model_run_id) REFERENCES public.model_runs(model_run_id);


--
-- TOC entry 3801 (class 2606 OID 16481)
-- Name: predictions predictions_reading_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.predictions
    ADD CONSTRAINT predictions_reading_id_fkey FOREIGN KEY (reading_id) REFERENCES public.sensor_readings(reading_id);


--
-- TOC entry 3795 (class 2606 OID 16437)
-- Name: sensor_readings sensor_readings_dataset_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.sensor_readings
    ADD CONSTRAINT sensor_readings_dataset_id_fkey FOREIGN KEY (dataset_id) REFERENCES public.datasets(dataset_id);


--
-- TOC entry 3796 (class 2606 OID 16442)
-- Name: sensor_readings sensor_readings_device_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.sensor_readings
    ADD CONSTRAINT sensor_readings_device_id_fkey FOREIGN KEY (device_id) REFERENCES public.devices(device_id);


--
-- TOC entry 3797 (class 2606 OID 16447)
-- Name: sensor_readings sensor_readings_experiment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: shubhamgupta
--

ALTER TABLE ONLY public.sensor_readings
    ADD CONSTRAINT sensor_readings_experiment_id_fkey FOREIGN KEY (experiment_id) REFERENCES public.experiments(experiment_id);


-- Completed on 2026-10-21 05:29:28 IST

--
-- PostgreSQL database dump complete
--


--
-- Cloud deployment seed records for the simulator.
-- These IDs must remain aligned with VirtualESP32 and simulator ML validation.
--

INSERT INTO public.datasets (
    dataset_id,
    name,
    data_type,
    description
)
OVERRIDING SYSTEM VALUE
VALUES (
    4,
    'EnergyFlow Simulator Dataset',
    'synthetic',
    'Synthetic telemetry generated by the EnergyFlow virtual ESP32 simulator.'
);

INSERT INTO public.devices (
    device_id,
    device_name,
    device_type,
    data_source,
    location_label,
    is_active
)
OVERRIDING SYSTEM VALUE
VALUES (
    4,
    'EnergyFlow Simulator Device',
    'simulator',
    'synthetic',
    'Virtual simulator',
    TRUE
);

-- Advance identity sequences so future generated IDs do not collide with ID 4.
SELECT setval(
    pg_get_serial_sequence('public.datasets', 'dataset_id'),
    4,
    TRUE
);

SELECT setval(
    pg_get_serial_sequence('public.devices', 'device_id'),
    4,
    TRUE
);
