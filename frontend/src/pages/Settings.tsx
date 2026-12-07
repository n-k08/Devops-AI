import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, ShieldCheck } from "lucide-react";
import { settingsApi, type LLMSettings } from "../api/settings.api";
import { errorMessage } from "../api/client";
import { ErrorBox, Loading } from "../components/Feedback";

function SettingsForm({ settings }: { settings: LLMSettings }) {
  const cache = useQueryClient();
  const [provider, setProvider] = useState(settings.provider);
  const save = useMutation({
    mutationFn: settingsApi.save,
    onSuccess: () => cache.invalidateQueries({ queryKey: ["llm-settings"] }),
  });
  const test = useMutation({ mutationFn: settingsApi.test });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    save.mutate(
      {
        provider,
        model: String(data.get("model")),
        api_key: String(data.get("api_key")) || undefined,
        clear_api_key: data.get("clear_api_key") === "on",
        default_max_attempts: Number(data.get("attempts")),
      },
      {
        onSuccess: () => {
          const input = form.elements.namedItem("api_key") as HTMLInputElement;
          input.value = "";
          test.reset();
        },
      },
    );
  }
  return (
    <section className="panel project-form settings-form">
      <div className="panel-heading">
        <h2>LLM provider</h2>
        <KeyRound size={18} />
      </div>
      <p>
        Choose a model available to your account. Model access, quotas, and
        pricing depend on your provider.
      </p>
      {save.isError && <ErrorBox message={errorMessage(save.error)} />}
      <form onSubmit={submit}>
        <label>
          Provider
          <select
            value={provider}
            onChange={(event) =>
              setProvider(event.target.value as LLMSettings["provider"])
            }
          >
            <option value="gemini">Google Gemini</option>
            <option value="groq">Groq</option>
            <option value="openrouter">OpenRouter</option>
          </select>
        </label>
        <label>
          Model ID
          <input
            name="model"
            required
            maxLength={150}
            defaultValue={settings.model}
            placeholder="Enter a model available in your account"
            pattern="[a-zA-Z0-9_./:@\-]+"
          />
        </label>
        <label>
          API key
          <input
            name="api_key"
            type="password"
            autoComplete="off"
            maxLength={4096}
            placeholder={
              settings.key_configured
                ? "Key configured — leave blank to keep it"
                : "Enter your provider API key"
            }
          />
        </label>
        <p className="key-note">
          <ShieldCheck size={16} />
          Keys are encrypted on the server and are never returned to the
          browser.
        </p>
        <label className="checkbox-label">
          <input type="checkbox" name="clear_api_key" />
          Remove the saved key
        </label>
        <label>
          Maximum repair attempts
          <select name="attempts" defaultValue={settings.default_max_attempts}>
            <option value="1">1 attempt</option>
            <option value="2">2 attempts</option>
            <option value="3">3 attempts</option>
          </select>
        </label>
        <div className="action-row">
          <button className="button primary" disabled={save.isPending}>
            {save.isPending ? "Saving…" : "Save settings"}
          </button>
          <button
            className="button secondary"
            type="button"
            disabled={test.isPending || save.isPending}
            onClick={() => test.mutate()}
          >
            {test.isPending ? "Testing connection…" : "Test saved connection"}
          </button>
        </div>
      </form>
      {save.isSuccess && (
        <p className="success-text" role="status">
          Settings saved. The key field has been cleared.
        </p>
      )}
      {test.isError && <ErrorBox message={errorMessage(test.error)} />}
      {test.isSuccess &&
        (test.data.ok ? (
          <p className="success-text" role="status">
            Provider responded successfully in {test.data.latency_ms} ms.
          </p>
        ) : (
          <ErrorBox
            message={`Connection failed: ${test.data.error_code}. Check the key, model access, and provider quota.`}
          />
        ))}
    </section>
  );
}
export function Settings() {
  const query = useQuery({
    queryKey: ["llm-settings"],
    queryFn: settingsApi.get,
  });
  return (
    <>
      <div className="page-title">
        <div>
          <span className="eyebrow">WORKSPACE PREFERENCES</span>
          <h1>Settings</h1>
          <p>Configure the provider behind your engineering agents.</p>
        </div>
      </div>
      {query.isPending ? (
        <Loading />
      ) : query.isError ? (
        <ErrorBox message={errorMessage(query.error)} />
      ) : (
        <SettingsForm settings={query.data} />
      )}
    </>
  );
}
