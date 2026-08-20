import React from 'react';

const INTEGRATIONS = [
  { id: 'database', title: 'Database' },
  { id: 'api', title: 'REST API' },
  { id: 'apps', title: 'Third-party' },
];

function IntegrationsSection() {
  return (
    <div className="integrations-section">
      <div className="integrations-header">
        <span className="integrations-title">Integrations</span>
        <span className="integrations-badge">Soon</span>
      </div>
      <ul className="integrations-list">
        {INTEGRATIONS.map((item) => (
          <li key={item.id} className="integration-item">
            {item.title}
          </li>
        ))}
      </ul>
    </div>
  );
}

export default IntegrationsSection;
