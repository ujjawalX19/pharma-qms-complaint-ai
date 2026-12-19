/**
 * Root Cause Recommendation and CAPA Recommendation - the output of the
 * root_cause and capa_recommend nodes.
 *
 * Both are presented as proposals for a quality officer to approve, never as
 * conclusions: a root cause is only established by a completed investigation.
 */

export default function Recommendations({ rootCauses, capa }) {
  const hasCauses = rootCauses?.length > 0;
  const hasCapa =
    capa && (capa.corrective_actions?.length || capa.preventive_actions?.length);

  if (!hasCauses && !hasCapa) return null;

  return (
    <>
      {hasCauses && (
        <div className="rec-card">
          <div className="rec-head">
            <h3 className="mini-title">Root Cause Hypotheses</h3>
            <span className="rec-note">to investigate</span>
          </div>
          <ul className="cause-list">
            {rootCauses.map((c, i) => (
              <li key={i}>
                <div className="cause-top">
                  <span className="cause-cat">{c.category}</span>
                  <span
                    className={`cause-conf ${(c.confidence || "").toLowerCase()}`}
                  >
                    {c.confidence}
                  </span>
                </div>
                <p className="cause-text">{c.hypothesis}</p>
                {c.investigation_step && (
                  <p className="cause-step">{c.investigation_step}</p>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}

      {hasCapa && (
        <div className="rec-card">
          <div className="rec-head">
            <h3 className="mini-title">CAPA Proposal</h3>
            {capa.target_days != null && (
              <span className="rec-note">{capa.target_days} day target</span>
            )}
          </div>

          {capa.corrective_actions?.length > 0 && (
            <>
              <h4 className="rec-sub">Corrective</h4>
              <ol className="rec-actions">
                {capa.corrective_actions.map((a, i) => (
                  <li key={i}>{a}</li>
                ))}
              </ol>
            </>
          )}

          {capa.preventive_actions?.length > 0 && (
            <>
              <h4 className="rec-sub">Preventive</h4>
              <ol className="rec-actions">
                {capa.preventive_actions.map((a, i) => (
                  <li key={i}>{a}</li>
                ))}
              </ol>
            </>
          )}

          {capa.effectiveness_check && (
            <p className="rec-eff">
              <strong>Effectiveness check:</strong> {capa.effectiveness_check}
            </p>
          )}
          {capa.owner && <p className="risk-model">Owner: {capa.owner}</p>}
        </div>
      )}
    </>
  );
}
