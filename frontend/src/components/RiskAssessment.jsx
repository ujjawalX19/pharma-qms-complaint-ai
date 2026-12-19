/**
 * AI Copilot Risk Assessment - rendered from the risk_assess node's output.
 */

export default function RiskAssessment({ risk }) {
  if (!risk) return null;

  const level = (risk.risk_level || "").toLowerCase();

  return (
    <div className="risk-card">
      <div className="risk-head">
        <h3 className="mini-title">AI Copilot Risk Assessment</h3>
        <span className={`risk-badge ${level}`}>{risk.risk_level}</span>
      </div>

      <div className="risk-score">
        <div className="track">
          <div className={`fill ${level}`} style={{ width: `${risk.risk_score ?? 0}%` }} />
        </div>
        <span className="pct">{risk.risk_score ?? 0}/100</span>
      </div>

      {risk.rationale && <p className="risk-text">{risk.rationale}</p>}

      <dl className="risk-meta">
        {risk.patient_safety_impact && (
          <>
            <dt>Patient safety</dt>
            <dd>{risk.patient_safety_impact}</dd>
          </>
        )}
        {risk.regulatory_reportable && (
          <>
            <dt>Regulatory reportable</dt>
            <dd>{risk.regulatory_reportable}</dd>
          </>
        )}
      </dl>

      {risk.recommended_actions?.length > 0 && (
        <>
          <h4 className="risk-sub">Recommended actions</h4>
          <ol className="risk-actions">
            {risk.recommended_actions.map((a, i) => (
              <li key={i}>{a}</li>
            ))}
          </ol>
        </>
      )}

      {risk.model_used && <p className="risk-model">Model: {risk.model_used}</p>}
    </div>
  );
}
