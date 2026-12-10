/**
 * Deterministic, constrained filling.
 *
 * Only field ids that exist in the current page registry and values approved by
 * the user in the review panel can reach this module. It never evaluates code
 * or trusts selectors supplied by the server.
 */

export interface FillOutcome {
  fieldId: string;
  ok: boolean;
  error?: string;
}

export interface UndoEntry {
  element: HTMLElement;
  kind: "text" | "select" | "checkbox" | "radio";
  previous: string;
  radioName?: string;
}

function setNativeValue(element: HTMLInputElement | HTMLTextAreaElement, value: string): void {
  const prototype =
    element instanceof HTMLTextAreaElement
      ? HTMLTextAreaElement.prototype
      : HTMLInputElement.prototype;
  const descriptor = Object.getOwnPropertyDescriptor(prototype, "value");
  if (descriptor?.set) descriptor.set.call(element, value);
  else element.value = value;
  element.dispatchEvent(new InputEvent("input", { bubbles: true, data: value }));
  element.dispatchEvent(new Event("change", { bubbles: true }));
  element.dispatchEvent(new Event("blur", { bubbles: true }));
}

function normalize(value: string): string {
  return value.toLowerCase().replace(/[^\w\u0C80-\u0CFF\u0900-\u097F]+/g, " ").trim();
}

function matchOption(options: HTMLOptionElement[], value: string): HTMLOptionElement | undefined {
  const wanted = normalize(value);
  return (
    options.find((option) => normalize(option.value) === wanted) ||
    options.find((option) => normalize(option.textContent || "") === wanted) ||
    options.find((option) => normalize(option.textContent || "").includes(wanted)) ||
    options.find((option) => wanted.includes(normalize(option.textContent || "")))
  );
}

export function captureUndo(element: HTMLElement): UndoEntry {
  if (element instanceof HTMLInputElement) {
    if (element.type === "checkbox") {
      return { element, kind: "checkbox", previous: element.checked ? "true" : "false" };
    }
    if (element.type === "radio") {
      return { element, kind: "radio", previous: element.checked ? element.value : "", radioName: element.name };
    }
    return { element, kind: "text", previous: element.value };
  }
  if (element instanceof HTMLTextAreaElement) {
    return { element, kind: "text", previous: element.value };
  }
  if (element instanceof HTMLSelectElement) {
    return { element, kind: "select", previous: element.value };
  }
  return { element, kind: "text", previous: "" };
}

export function fillField(element: HTMLElement | undefined, value: string, fieldType: string): FillOutcome {
  if (!element) {
    return { fieldId: "", ok: false, error: "The field is no longer on this page." };
  }
  const trimmed = value.trim();
  if (!trimmed) return { fieldId: "", ok: false, error: "The value is empty." };

  try {
    if (element instanceof HTMLInputElement && (element.type === "radio" || fieldType === "radio")) {
      const group = element.name
        ? Array.from(
            document.querySelectorAll<HTMLInputElement>(
              `input[type="radio"][name="${CSS.escape(element.name)}"]`
            )
          )
        : [element];
      const wanted = normalize(trimmed);
      const target = group.find((radio) => {
        const label =
          document.querySelector(`label[for="${CSS.escape(radio.id)}"]`)?.textContent || radio.value;
        const normalizedLabel = normalize(label);
        return (
          normalize(radio.value) === wanted ||
          normalizedLabel === wanted ||
          normalizedLabel.includes(wanted) ||
          wanted.includes(normalizedLabel)
        );
      });
      if (!target) return { fieldId: "", ok: false, error: "No matching option on the page." };
      target.click();
      target.dispatchEvent(new Event("change", { bubbles: true }));
      return { fieldId: "", ok: true };
    }

    if (element instanceof HTMLInputElement && (element.type === "checkbox" || fieldType === "checkbox")) {
      const shouldCheck = ["true", "yes", "checked", "1"].includes(normalize(trimmed));
      element.checked = shouldCheck;
      element.dispatchEvent(new Event("change", { bubbles: true }));
      element.dispatchEvent(new Event("input", { bubbles: true }));
      return { fieldId: "", ok: true };
    }

    if (element instanceof HTMLSelectElement) {
      const option = matchOption(Array.from(element.options), trimmed);
      if (!option) return { fieldId: "", ok: false, error: "No matching option in the list." };
      const descriptor = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value");
      if (descriptor?.set) descriptor.set.call(element, option.value);
      else element.value = option.value;
      element.dispatchEvent(new Event("input", { bubbles: true }));
      element.dispatchEvent(new Event("change", { bubbles: true }));
      element.dispatchEvent(new Event("blur", { bubbles: true }));
      return { fieldId: "", ok: true };
    }

    if (element instanceof HTMLInputElement) {
      const type = element.type;
      if (type === "date") {
        if (!/^\d{4}-\d{2}-\d{2}$/.test(trimmed)) {
          return { fieldId: "", ok: false, error: "The date is not in YYYY-MM-DD format." };
        }
      }
      if (type === "number" && Number.isNaN(Number(trimmed.replace(/,/g, "")))) {
        return { fieldId: "", ok: false, error: "The value is not a number." };
      }
      setNativeValue(element, type === "number" ? trimmed.replace(/,/g, "") : trimmed);
      element.focus({ preventScroll: true });
      return { fieldId: "", ok: true };
    }

    if (element instanceof HTMLTextAreaElement) {
      setNativeValue(element, trimmed);
      element.focus({ preventScroll: true });
      return { fieldId: "", ok: true };
    }

    return { fieldId: "", ok: false, error: "This kind of field cannot be filled automatically." };
  } catch {
    return { fieldId: "", ok: false, error: "The page rejected the value." };
  }
}

export function undoFill(entries: UndoEntry[]): void {
  for (const entry of entries) {
    try {
      if (entry.kind === "checkbox" && entry.element instanceof HTMLInputElement) {
        entry.element.checked = entry.previous === "true";
        entry.element.dispatchEvent(new Event("change", { bubbles: true }));
      } else if (entry.kind === "radio") {
        if (entry.radioName) {
          const radios = document.querySelectorAll<HTMLInputElement>(
            `input[type="radio"][name="${CSS.escape(entry.radioName)}"]`
          );
          radios.forEach((radio) => {
            radio.checked = radio.value === entry.previous;
          });
          radios[0]?.dispatchEvent(new Event("change", { bubbles: true }));
        }
      } else if (entry.element instanceof HTMLInputElement || entry.element instanceof HTMLTextAreaElement) {
        setNativeValue(entry.element, entry.previous);
      } else if (entry.element instanceof HTMLSelectElement) {
        entry.element.value = entry.previous;
        entry.element.dispatchEvent(new Event("change", { bubbles: true }));
      }
    } catch {
      /* best-effort undo */
    }
  }
}
