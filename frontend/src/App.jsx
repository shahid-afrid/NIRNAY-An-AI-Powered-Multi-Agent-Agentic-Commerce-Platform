import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './features/auth/AuthContext.jsx'
import RequireAuth from './features/auth/RequireAuth.jsx'
import AppLayout from './layouts/AppLayout.jsx'
import AssistantPage from './pages/assistant/AssistantPage.jsx'
import CartPage from './pages/cart/CartPage.jsx'
import CheckoutPage from './pages/checkout/CheckoutPage.jsx'
import LoginPage from './pages/auth/LoginPage.jsx'
import RegisterPage from './pages/auth/RegisterPage.jsx'
import DashboardPage from './pages/dashboard/DashboardPage.jsx'
import HomePage from './pages/HomePage.jsx'
import NotFoundPage from './pages/NotFoundPage.jsx'
import OrderPage from './pages/orders/OrderPage.jsx'
import OrdersPage from './pages/orders/OrdersPage.jsx'
import ReceiptPage from './pages/receipts/ReceiptPage.jsx'
import ReceiptsPage from './pages/receipts/ReceiptsPage.jsx'

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppLayout>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route
              path="/dashboard"
              element={
                <RequireAuth>
                  <DashboardPage />
                </RequireAuth>
              }
            />
            <Route
              path="/assistant"
              element={
                <RequireAuth>
                  <AssistantPage />
                </RequireAuth>
              }
            />
            <Route
              path="/cart"
              element={
                <RequireAuth>
                  <CartPage />
                </RequireAuth>
              }
            />
            <Route
              path="/checkout"
              element={
                <RequireAuth>
                  <CheckoutPage />
                </RequireAuth>
              }
            />
            <Route
              path="/receipts"
              element={
                <RequireAuth>
                  <ReceiptsPage />
                </RequireAuth>
              }
            />
            <Route
              path="/receipts/:id"
              element={
                <RequireAuth>
                  <ReceiptPage />
                </RequireAuth>
              }
            />
            <Route
              path="/orders"
              element={
                <RequireAuth>
                  <OrdersPage />
                </RequireAuth>
              }
            />
            <Route
              path="/orders/:id"
              element={
                <RequireAuth>
                  <OrderPage />
                </RequireAuth>
              }
            />
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </AppLayout>
      </AuthProvider>
    </BrowserRouter>
  )
}
