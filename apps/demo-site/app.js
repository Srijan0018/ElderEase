/**
 * Sample pension application — client-side validation and review only.
 * Nothing is submitted to a server. Autofill from the ElderEase extension is
 * detected through normal input/change events, exactly like a real site.
 */

const REQUIRED_FIELDS = [
  "fullName",
  "dob",
  "gender",
  "maritalStatus",
  "occupation",
  "aadhaarLast4",
  "mobile",
  "address",
  "district",
  "state",
  "pincode",
  "annualIncome",
  "bankAccount",
  "ifsc",
];

const form = document.getElementById("application");
const progressFill = document.getElementById("progress-fill");
const progressBar = document.getElementById("progress-bar");
const progressLabel = document.getElementById("progress-label");
const review = document.getElementById("review");
const reviewList = document.getElementById("review-list");
const reviewNote = document.getElementById("review-note");
const reviewRef = document.getElementById("review-ref");
const printButton = document.getElementById("print-button");

const fieldLabel = (name) => {
  const label = form.querySelector(`label[for="${name}"]`);
  return label ? label.textContent.replace("*", "").trim() : name;
};

function valueOf(name) {
  const field = form.elements[name];
  if (!field) return "";
  if (field.type === "checkbox") return field.checked ? "Yes" : "";
  return String(field.value || "").trim();
}

function completedCount() {
  return REQUIRED_FIELDS.filter((name) => valueOf(name).length > 0).length;
}

function updateProgress() {
  const completed = completedCount();
  const percent = Math.round((completed / REQUIRED_FIELDS.length) * 100);
  progressFill.style.width = `${percent}%`;
  progressBar.setAttribute("aria-valuenow", String(percent));
  progressLabel.textContent = `${completed} of ${REQUIRED_FIELDS.length} required details completed`;
}

function setError(name, message) {
  const field = form.elements[name];
  const error = form.querySelector(`[data-error-for="${name}"]`);
  if (field) {
    if (message) field.setAttribute("aria-invalid", "true");
    else field.removeAttribute("aria-invalid");
  }
  if (error) {
    error.hidden = !message;
    error.textContent = message || "";
  }
}

function validate() {
  const errors = {};
  for (const name of REQUIRED_FIELDS) {
    if (!valueOf(name)) {
      errors[name] = `Please enter ${fieldLabel(name).toLowerCase()}.`;
    }
  }

  const dob = valueOf("dob");
  if (dob) {
    const birth = new Date(`${dob}T00:00:00`);
    const today = new Date();
    let age = today.getFullYear() - birth.getFullYear();
    const monthDiff = today.getMonth() - birth.getMonth();
    if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < birth.getDate())) age -= 1;
    if (Number.isNaN(age)) errors.dob = "Please enter a valid date of birth.";
    else if (age < 60) errors.dob = "This pension is for applicants aged 60 or above (sample validation).";
  }

  const mobile = valueOf("mobile");
  if (mobile && !/^[6-9]\d{9}$/.test(mobile)) {
    errors.mobile = "Enter a 10-digit Indian mobile number starting with 6, 7, 8 or 9.";
  }

  const pincode = valueOf("pincode");
  if (pincode && !/^\d{6}$/.test(pincode)) errors.pincode = "A PIN code has exactly six digits.";

  const aadhaar = valueOf("aadhaarLast4");
  if (aadhaar && !/^\d{4}$/.test(aadhaar)) errors.aadhaarLast4 = "Enter only the last four digits.";

  const ifsc = valueOf("ifsc");
  if (ifsc && !/^[A-Za-z]{4}0[A-Za-z0-9]{6}$/.test(ifsc)) {
    errors.ifsc = "An IFSC code has 11 characters, like SBIN0001234.";
  }

  const email = valueOf("email");
  if (email && !/^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/.test(email)) {
    errors.email = "Please check the email address.";
  }

  if (form.elements.declaration && !form.elements.declaration.checked) {
    errors.declaration = "Please read and tick the declaration yourself.";
  }

  for (const name of [...REQUIRED_FIELDS, "email", "declaration"]) setError(name, errors[name] || "");
  return errors;
}

function showReview() {
  reviewList.innerHTML = "";
  const summaryFields = [
    ...REQUIRED_FIELDS,
    "email",
    "rationCard",
    "spouseName",
    "dependants",
    "purpose",
  ];
  for (const name of summaryFields) {
    const value = valueOf(name);
    if (!value) continue;
    const dt = document.createElement("dt");
    dt.textContent = fieldLabel(name);
    const dd = document.createElement("dd");
    dd.textContent = value;
    reviewList.append(dt, dd);
  }
  reviewNote.textContent =
    "All required answers are present. In this demonstration nothing has been sent to any office. " +
    "You can print this page for your records.";
  reviewRef.textContent = `DEMO-${new Date().getFullYear()}-${Math.floor(100000 + Math.random() * 900000)}`;
  review.hidden = false;
  review.scrollIntoView({ behavior: "smooth", block: "start" });
}

form.addEventListener("input", () => {
  updateProgress();
});

form.addEventListener("change", () => {
  updateProgress();
});

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const errors = validate();
  const names = Object.keys(errors);
  if (names.length) {
    review.hidden = true;
    const first = form.elements[names[0]];
    if (first && typeof first.focus === "function") first.focus();
    return;
  }
  showReview();
});

form.addEventListener("reset", () => {
  review.hidden = true;
  const shownErrors = form.querySelectorAll("[data-error-for]");
  shownErrors.forEach((node) => {
    node.hidden = true;
    node.textContent = "";
  });
  form.querySelectorAll("[aria-invalid]").forEach((field) => field.removeAttribute("aria-invalid"));
  window.setTimeout(updateProgress, 0);
});

if (printButton) {
  printButton.addEventListener("click", () => window.print());
}

updateProgress();

// Expose a tiny helper for the manual QA checklist (does not fill anything).
window.__ELDEREASE_DEMO__ = {
  requiredFields: REQUIRED_FIELDS,
  completedCount,
};
