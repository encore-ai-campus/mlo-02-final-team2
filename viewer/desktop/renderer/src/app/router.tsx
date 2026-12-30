import { createHashRouter, Navigate } from 'react-router'
import { ApprovePage } from '@pages/approve/ApprovePage'
import { EventsPage } from '@pages/events/EventsPage'
import { HomesPage } from '@pages/homes/HomesPage'
import { LoginPage } from '@pages/login/LoginPage'
import { SettingsPage } from '@pages/settings/SettingsPage'
import { ZonesPage } from '@pages/zones/ZonesPage'
import { Shell } from './Shell'

export const router = createHashRouter([
  {
    element: <Shell />,
    children: [
      { path: '/login', element: <LoginPage /> },
      { path: '/approve', element: <ApprovePage /> },
      { path: '/homes', element: <HomesPage /> },
      { path: '/homes/:homeId/events/:eventId?', element: <EventsPage /> },
      { path: '/homes/:homeId/zones', element: <ZonesPage /> },
      { path: '/settings', element: <SettingsPage /> },
      { path: '*', element: <Navigate to="/homes" replace /> },
    ],
  },
])
