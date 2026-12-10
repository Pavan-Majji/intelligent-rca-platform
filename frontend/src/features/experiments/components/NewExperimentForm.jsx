import { useState } from "react";
import { Button, ErrorState, FormField, Input, Select } from "@/components";
import { useAsync } from "@/hooks";
import { experimentsApi, servicesApi } from "@/services/api";
import { DURATION_LIMITS, FAULT_TYPE_OPTIONS } from "../constants";
import styles from "./Experiments.module.css";

/**
 * Form that queues a new experiment (POST /experiments/run).
 * @param {{ onCreated: (experiment: any) => void, onCancel: () => void }} props
 */
export function NewExperimentForm({ onCreated, onCancel }) {
  const services = useAsync((signal) => servicesApi.list({ limit: 100 }, signal), []);
  const [faultType, setFaultType] = useState("");
  const [target, setTarget] = useState("");
  const [duration, setDuration] = useState(String(DURATION_LIMITS.default));
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState(null);

  const seconds = Number(duration);
  const durationError =
    Number.isInteger(seconds) && seconds >= DURATION_LIMITS.min && seconds <= DURATION_LIMITS.max
      ? null
      : `Enter whole seconds between ${DURATION_LIMITS.min} and ${DURATION_LIMITS.max}.`;
  const canSubmit = faultType && target && !durationError && !submitting;

  async function handleSubmit(event) {
    event.preventDefault();
    if (!canSubmit) return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      const created = await experimentsApi.run({
        fault_type: faultType,
        target_service: target,
        duration_seconds: seconds,
      });
      onCreated(created);
    } catch (error) {
      setSubmitError(error);
    } finally {
      setSubmitting(false);
    }
  }

  const serviceOptions = (services.data?.items ?? []).map((service) => ({
    value: service.name,
    label: service.name,
  }));

  return (
    <form onSubmit={handleSubmit} className={styles.form} noValidate>
      <FormField label="Fault type" htmlFor="new-fault">
        <Select
          id="new-fault"
          value={faultType}
          placeholder="Choose..."
          options={FAULT_TYPE_OPTIONS}
          onChange={(event) => setFaultType(event.target.value)}
          required
        />
      </FormField>
      <FormField label="Target service" htmlFor="new-target" error={services.error?.message}>
        <Select
          id="new-target"
          value={target}
          placeholder={services.loading ? "Loading..." : "Choose..."}
          options={serviceOptions}
          onChange={(event) => setTarget(event.target.value)}
          required
        />
      </FormField>
      <FormField label="Duration (seconds)" htmlFor="new-duration" error={durationError}>
        <Input
          id="new-duration"
          type="number"
          inputMode="numeric"
          min={DURATION_LIMITS.min}
          max={DURATION_LIMITS.max}
          value={duration}
          onChange={(event) => setDuration(event.target.value)}
        />
      </FormField>
      <div className={styles.formActions}>
        <Button type="submit" loading={submitting} disabled={!canSubmit}>
          Queue experiment
        </Button>
        <Button variant="ghost" onClick={onCancel}>
          Cancel
        </Button>
      </div>
      {submitError && <ErrorState error={submitError} />}
    </form>
  );
}
