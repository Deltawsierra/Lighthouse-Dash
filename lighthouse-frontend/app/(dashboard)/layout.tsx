'use client';

import { useState } from 'react';
import { Layout } from 'antd';
import MainSidebar from '~/components/MainSidebar';
import MainHeader from '~/components/MainHeader';
import { ThemeProvider } from '~/components/ThemeProvider';
import ThemeEffectsLayer from '~/components/ThemeEffectsLayer';
import { TablesProvider } from '~/components/TablesProvider';
import AuthGuard from '~/components/AuthGuard';

const { Content } = Layout;

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <ThemeProvider>
      <AuthGuard>
        <TablesProvider>
          <ThemeEffectsLayer />
          <Layout style={{ minHeight: '100vh', position: 'relative', zIndex: 2, display: 'flex', flexDirection: 'row' }}>
            <MainSidebar collapsed={collapsed} onCollapse={setCollapsed} />

            <Layout style={{ background: 'transparent' }}>
              <MainHeader collapsed={collapsed} onToggle={() => setCollapsed(!collapsed)} />

              <Content
                style={{ background: 'var(--content-bg)', minHeight: 'calc(100vh - 64px)', transition: 'background-color 0.3s ease', position: 'relative', zIndex: 2 }}
                data-testid="main-content"
              >
                {children}
              </Content>
            </Layout>
          </Layout>
        </TablesProvider>
      </AuthGuard>
    </ThemeProvider>
  );
}
