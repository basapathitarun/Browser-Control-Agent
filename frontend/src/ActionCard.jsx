// frontend/src/ActionCard.jsx
import React from 'react';

const ActionCard = ({ action, target, details }) => {
  // Map actions to specific colors/icons for better UX
  const actionColors = {
    'navigate': 'bg-blue-100 text-blue-800',
    'type': 'bg-yellow-100 text-yellow-800',
    'click': 'bg-green-100 text-green-800',
    'extract': 'bg-purple-100 text-purple-800',
    'status': 'bg-gray-100 text-gray-800',
    'NLU': 'bg-indigo-100 text-indigo-800',
  };

  const colorClass = actionColors[action] || 'bg-gray-200 text-gray-700';

  return (
    <div className="action-card bg-white p-3 rounded-lg shadow-sm my-2 border border-gray-300">
      <div className="flex justify-between items-center mb-1">
        <span className={`px-2 py-0.5 text-xs font-semibold rounded-full ${colorClass}`}>
          {action.toUpperCase()}
        </span>
        {/* Placeholder for status chips if needed later */}
      </div>
      <p className="text-sm font-medium text-gray-900 break-words">
        {action === 'navigate' ? `URL: ${target}` : `Target: ${target}`}
      </p>
      {details && (
        <p className="text-xs text-gray-500 mt-1 italic break-words">
          {details}
        </p>
      )}
    </div>
  );
};

export default ActionCard;