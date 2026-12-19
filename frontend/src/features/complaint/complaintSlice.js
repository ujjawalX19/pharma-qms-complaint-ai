/**
 * Redux slice for the "Log Customer Complaint" form.
 *
 * The AI extraction result arrives from the intake slice and is written here
 * by the `applyExtraction` reducer, which is what makes the form fields flip
 * from "Awaiting AI extraction..." to real values.
 */

import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";

import { api } from "../../api/client";

/** Every field on the form, in the order the four sections render them. */
export const EMPTY_FIELDS = {
  // 1. Origin & customer details
  complaint_source: "",
  customer_name: "",
  // 2. Product & batch identification
  product_name: "",
  product_strength: "",
  batch_number: "",
  manufacturing_date: "",
  expiry_date: "",
  quantity_affected: "",
  quantity_unit: "kg",
  // 3. Complaint details
  complaint_type: "",
  complaint_date: "",
  description: "",
  // 4. Initial assessment & priority
  initial_severity: "",
  priority: "",
};

/** Fields the AI filled in on the last extraction - used to highlight them. */
const initialState = {
  fields: { ...EMPTY_FIELDS },
  aiFilled: [],
  status: "Pending Triage",
  saving: false,
  savedComplaint: null,
  error: null,
};

export const saveComplaint = createAsyncThunk(
  "complaint/save",
  async (_, { getState, rejectWithValue }) => {
    const { complaint, intake } = getState();
    const payload = {
      ...complaint.fields,
      // The API expects a number or null, never "".
      quantity_affected: complaint.fields.quantity_affected === ""
        ? null
        : Number(complaint.fields.quantity_affected),
      risk: intake.risk,
      source_filename: intake.sourceFilename,
    };
    try {
      return await api.saveComplaint(payload);
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

const complaintSlice = createSlice({
  name: "complaint",
  initialState,
  reducers: {
    setField(state, action) {
      const { name, value } = action.payload;
      state.fields[name] = value;
      // Once a human edits a field it is no longer "AI filled".
      state.aiFilled = state.aiFilled.filter((f) => f !== name);
    },
    resetForm(state) {
      state.fields = { ...EMPTY_FIELDS };
      state.aiFilled = [];
      state.savedComplaint = null;
      state.error = null;
    },
    /** Write the agent's extraction onto the form. */
    applyExtraction(state, action) {
      const extracted = action.payload || {};
      const filled = [];
      // Each document is a new complaint: start blank so a value the new one
      // lacks is never carried over from the previous customer or batch.
      state.fields = { ...EMPTY_FIELDS };
      state.savedComplaint = null;
      state.error = null;
      Object.keys(EMPTY_FIELDS).forEach((key) => {
        const value = extracted[key];
        if (value !== null && value !== undefined && value !== "") {
          state.fields[key] = String(value);
          filled.push(key);
        }
      });
      state.aiFilled = filled;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(saveComplaint.pending, (state) => {
        state.saving = true;
        state.error = null;
      })
      .addCase(saveComplaint.fulfilled, (state, action) => {
        state.saving = false;
        state.savedComplaint = action.payload;
      })
      .addCase(saveComplaint.rejected, (state, action) => {
        state.saving = false;
        state.error = action.payload || "Could not save the complaint.";
      });
  },
});

export const { setField, resetForm, applyExtraction } = complaintSlice.actions;
export default complaintSlice.reducer;
