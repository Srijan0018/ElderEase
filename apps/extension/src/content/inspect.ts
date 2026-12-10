/** Page inspection: only accessible names, types and help text — never HTML. */

import type { PageField, PageContext } from "../../../../shared/contracts";

const SKIP_TYPES = new Set([
  "hidden",
  "submit",
  "button",
  "reset",
  "image",
  "file",
  "color",
  "range",
  "password",
]);

const MAX_FIELDS = 80;

const ids = new WeakMap<Element, string>();
let counter = 0;

export function stableFieldId(element: Element): string {
  let id = ids.get(element);
  if (!id) {
    counter += 1;
    id = `ee-${counter}`;
    ids.set(element, id);
  }
  return id;
}

function textOf(element: Element | null): string {
  if (!element) return "";
  return (element.textContent || "").replace(/\s+/g, " ").trim();
}

function labelFor(field: Element): string {
  const element = field as HTMLInputElement;
  if (element.id) {
    const explicit = document.querySelector(`label[for="${CSS.escape(element.id)}"]`);
    if (explicit) return textOf(explicit).replace(/\*/g, "").trim();
  }
  const wrapping = field.closest("label");
  if (wrapping) return textOf(wrapping).replace(/\*/g, "").trim();
  return "";
}

function ariaLabel(field: Element): string {
  const direct = field.getAttribute("aria-label");
  if (direct) return direct.trim();
  const labelledBy = field.getAttribute("aria-labelledby");
  if (labelledBy) {
    return labelledBy
      .split(/\s+/)
      .map((id) => textOf(document.getElementById(id)))
      .filter(Boolean)
      .join(" ")
      .slice(0, 200);
  }
  return "";
}

function helpText(field: Element): string {
  const describedBy = field.getAttribute("aria-describedby");
  if (describedBy) {
    const text = describedBy
      .split(/\s+/)
      .map((id) => textOf(document.getElementById(id)))
      .filter(Boolean)
      .join(" ");
    if (text) return text.slice(0, 400);
  }
  const container = field.closest(".field, .form-group, fieldset, .checkbox-field");
  if (container) {
    const help = container.querySelector(".help, .hint, .description, small");
    if (help && !help.contains(field)) return textOf(help).slice(0, 400);
  }
  return "";
}

function isVisible(field: Element): boolean {
  const element = field as HTMLElement;
  if (!element.getClientRects().length) return false;
  const style = window.getComputedStyle(element);
  return style.visibility !== "hidden" && style.display !== "none";
}

function optionsFor(field: Element): string[] {
  if (field instanceof HTMLSelectElement) {
    return Array.from(field.options)
      .map((option) => option.textContent?.trim() || "")
      .filter(Boolean)
      .slice(0, 40);
  }
  if (field instanceof HTMLInputElement && field.type === "radio") {
    const group = field.name
      ? Array.from(
          document.querySelectorAll<HTMLInputElement>(
            `input[type="radio"][name="${CSS.escape(field.name)}"]`
          )
        )
      : [field];
    return group
      .map((radio) => labelFor(radio) || radio.value)
      .filter(Boolean)
      .slice(0, 20);
  }
  return [];
}

function currentValue(field: Element): string {
  if (field instanceof HTMLInputElement) {
    if (field.type === "password") return "";
    if (field.type === "checkbox" || field.type === "radio") return field.checked ? "checked" : "";
    return (field.value || "").slice(0, 200);
  }
  if (field instanceof HTMLTextAreaElement) return (field.value || "").slice(0, 200);
  if (field instanceof HTMLSelectElement) return field.options[field.selectedIndex]?.textContent?.trim() || "";
  return "";
}

function fieldType(field: Element): string {
  if (field instanceof HTMLTextAreaElement) return "textarea";
  if (field instanceof HTMLSelectElement) return "select";
  if (field instanceof HTMLInputElement) {
    const type = (field.type || "text").toLowerCase();
    if (type === "radio") return "radio";
    if (type === "checkbox") return "checkbox";
    if (["text", "number", "date", "email", "tel", "password", "file"].includes(type)) return type;
    return "text";
  }
  return "unknown";
}

export function collectFields(): { fields: PageField[]; registry: Map<string, HTMLElement> } {
  const registry = new Map<string, HTMLElement>();
  const fields: PageField[] = [];

  const candidates = Array.from(
    document.querySelectorAll<HTMLElement>("input, select, textarea")
  ).filter((element) => {
    if (element.closest("#elderease-root")) return false;
    if (element.hasAttribute("data-ee-ignore")) return false;
    if (element instanceof HTMLInputElement) {
      const type = (element.type || "text").toLowerCase();
      if (SKIP_TYPES.has(type) || type === "password") return false;
      if (type === "radio" && !element.name) return false;
      if (type === "radio") {
        // Only one entry per radio group; the first visible radio represents it.
        const group = document.querySelectorAll<HTMLInputElement>(
          `input[type="radio"][name="${CSS.escape(element.name)}"]`
        );
        if (group[0] !== element) return false;
        if (!Array.from(group).some((radio) => isVisible(radio))) return false;
        return true;
      }
    }
    if (element.hasAttribute("disabled") || element.hasAttribute("readonly")) return false;
    return isVisible(element);
  });

  for (const element of candidates.slice(0, MAX_FIELDS)) {
    const fieldId = stableFieldId(element);
    registry.set(fieldId, element);
    const explicit = labelFor(element);
    const aria = ariaLabel(element);
    const placeholder = element.getAttribute("placeholder") || "";
    const type = fieldType(element);
    fields.push({
      field_id: fieldId,
      label: (explicit || aria || placeholder || element.getAttribute("name") || "").slice(0, 200),
      type: type as PageField["type"],
      name: element.getAttribute("name") || undefined,
      id: element.id || undefined,
      placeholder: placeholder ? placeholder.slice(0, 200) : undefined,
      aria_label: aria ? aria.slice(0, 200) : undefined,
      required: element.hasAttribute("required") || element.getAttribute("aria-required") === "true",
      options: optionsFor(element),
      help_text: helpText(element) || undefined,
      current_value: currentValue(element),
      autocomplete: element.getAttribute("autocomplete") || undefined,
      visible: true,
    });
  }

  return { fields, registry };
}

export function buildPageContext(): PageContext {
  const { fields } = collectFields();
  const headings = Array.from(document.querySelectorAll("h1, h2"))
    .map((heading) => (heading.textContent || "").replace(/\s+/g, " ").trim())
    .filter(Boolean)
    .slice(0, 4);
  return {
    url: location.href.slice(0, 2000),
    title: (document.title || "").slice(0, 300),
    headings,
    fields,
  };
}
