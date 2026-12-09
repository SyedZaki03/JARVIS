import React from 'react';
import { WorkspacesPanel } from '../components/WorkspacesPanel';

export const WorkspacesView: React.FC = () => {
  return (
    <div className="flex-1 overflow-y-auto p-6 space-y-6">
      <WorkspacesPanel />
    </div>
  );
};
