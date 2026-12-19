/**
 * The "Log Customer Complaint" panel - four numbered sections whose inputs
 * sit at "Awaiting AI extraction..." until the agent populates them.
 */

import { useDispatch, useSelector } from "react-redux";

import { resetForm, saveComplaint, setField } from "../features/complaint/complaintSlice";
import { resetIntake } from "../features/intake/intakeSlice";

const PLACEHOLDER = "Awaiting AI extraction...";

const COMPLAINT_TYPES = [
  "Product Quality Defect",
  "Packaging Defect",
  "Labelling Error",
  "Contamination / Foreign Matter",
  "Adverse Event",
  "Short Supply / Quantity Discrepancy",
  "Documentation Error",
  "Other",
];

const SECTIONS = [
  {
    number: 1,
    title: "Origin & Customer Details",
    rows: [
      [
        { name: "complaint_source", label: "Complaint Source" },
        { name: "customer_name", label: "Customer Name" },
      ],
    ],
  },
  {
    number: 2,
    title: "Product & Batch Identification",
    rows: [
      [
        { name: "product_name", label: "Product Name" },
        { name: "product_strength", label: "Product Strength/Grade" },
      ],
      [
        { name: "batch_number", label: "Batch/Lot Number" },
        { name: "manufacturing_date", label: "Manufacturing Date", type: "date" },
      ],
      [
        { name: "expiry_date", label: "Expiry Date", type: "date" },
        { name: "quantity_affected", label: "Quantity Affected", suffix: "unit" },
      ],
    ],
  },
  {
    number: 3,
    title: "Complaint Details",
    rows: [
      [
        { name: "complaint_type", label: "Complaint Type", options: COMPLAINT_TYPES },
        { name: "complaint_date", label: "Complaint Date", type: "date" },
      ],
      [{ name: "description", label: "Detailed Complaint Description", textarea: true }],
    ],
  },
  {
    number: 4,
    title: "Initial Assessment & Priority",
    rows: [
      [
        { name: "initial_severity", label: "Initial Severity", options: ["Critical", "Major", "Minor"] },
        { name: "priority", label: "Priority", options: ["High", "Medium", "Low"] },
      ],
    ],
  },
];

function Field({ spec }) {
  const dispatch = useDispatch();
  const value = useSelector((s) => s.complaint.fields[spec.name]) ?? "";
  const unit = useSelector((s) => s.complaint.fields.quantity_unit) || "kg";
  const isAiFilled = useSelector((s) => s.complaint.aiFilled.includes(spec.name));

  const onChange = (e) =>
    dispatch(setField({ name: spec.name, value: e.target.value }));

  const className = `control${isAiFilled ? " ai-filled" : ""}`;

  let control;
  if (spec.textarea) {
    control = (
      <textarea
        id={spec.name}
        className={className}
        rows={3}
        placeholder={PLACEHOLDER}
        value={value}
        onChange={onChange}
      />
    );
  } else if (spec.options) {
    // A select cannot show a placeholder, so an empty first option stands in.
    control = (
      <select
        id={spec.name}
        className={`${className} ${value ? "" : "is-empty"}`}
        value={value}
        onChange={onChange}
      >
        <option value="">{PLACEHOLDER}</option>
        {spec.options.map((opt) => (
          <option key={opt} value={opt}>
            {opt}
          </option>
        ))}
      </select>
    );
  } else {
    control = (
      <input
        id={spec.name}
        className={className}
        type={spec.type === "date" && value ? "date" : "text"}
        placeholder={PLACEHOLDER}
        value={value}
        onChange={onChange}
      />
    );
  }

  return (
    <div className="field">
      <label htmlFor={spec.name}>{spec.label}</label>
      {spec.suffix ? (
        <div className="with-suffix">
          {control}
          <span className="suffix">{unit}</span>
        </div>
      ) : (
        control
      )}
    </div>
  );
}

export default function ComplaintForm() {
  const dispatch = useDispatch();
  const { status, saving, savedComplaint, error } = useSelector((s) => s.complaint);

  const handleReset = () => {
    dispatch(resetForm());
    dispatch(resetIntake());
  };

  return (
    <section className="panel form-panel">
      <header className="panel-head">
        <div>
          <h1>Log Customer Complaint</h1>
          <p>API &amp; FDF Quality Assurance Module</p>
        </div>
        <span className="status-chip">{status}</span>
      </header>

      {SECTIONS.map((section) => (
        <div className="section" key={section.number}>
          <h2 className="section-title">
            <span className="section-number">{section.number}.</span>
            {section.title}
          </h2>
          {section.rows.map((row, i) => (
            <div className={`row${row.length === 1 ? " row-full" : ""}`} key={i}>
              {row.map((spec) => (
                <Field spec={spec} key={spec.name} />
              ))}
            </div>
          ))}
        </div>
      ))}

      {error && <div className="banner banner-error">{error}</div>}
      {savedComplaint && (
        <div className="banner banner-ok">
          Saved as <strong>{savedComplaint.complaint_number}</strong> with status{" "}
          {savedComplaint.status}.
        </div>
      )}

      <footer className="form-actions">
        <button type="button" className="btn btn-ghost" onClick={handleReset}>
          <span aria-hidden="true">&#8634;</span> Reset Form
        </button>
        <button
          type="button"
          className="btn btn-primary"
          disabled={saving}
          onClick={() => dispatch(saveComplaint())}
        >
          <span aria-hidden="true">&#128190;</span>{" "}
          {saving ? "Saving..." : "Save Complaint"}
        </button>
      </footer>
    </section>
  );
}
