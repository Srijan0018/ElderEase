import { useEffect, useState } from "react";
import { request } from "./client";
import type { ProvidersStatus } from "../../../../shared/contracts";

export function useProviders(): { providers: ProvidersStatus | null; error: string } {
  const [providers, setProviders] = useState<ProvidersStatus | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    request<ProvidersStatus>("/v1/providers/status")
      .then((data) => {
        if (active) setProviders(data);
      })
      .catch((err: Error) => {
        if (active) setError(err.message);
      });
    return () => {
      active = false;
    };
  }, []);

  return { providers, error };
}
