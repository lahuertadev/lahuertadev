import * as React from "react";
import * as ReactDOM from "react-dom/client";
import { createBrowserRouter, Navigate, RouterProvider } from "react-router-dom";
import { GoogleOAuthProvider } from "@react-oauth/google";
import { ThemeProvider } from "@mui/material/styles";
import getTheme from "./theme";
import "./index.css";
import "./api/axiosConfig";
import { AuthProvider } from "./context/AuthContext";
import { ThemeModeProvider } from "./context/ThemeModeContext";
import { ToastProvider } from "./context/ToastContext";
import App from "./App";
import Home from './pages/home';
import NewsHistory from './pages/novedad/NewsHistory';
import TutorialList from './pages/tutorial/TutorialList';
import ExpenseForm from "./pages/gasto/form/ExpenseForm";
import ExpenseDetail from "./pages/gasto/detail/ExpenseDetail";
import ExpenseList from "./pages/gasto/list";
import ClientForm from "./pages/cliente/form/ClientForm";
import ClientsList from "./pages/cliente/list";
import ClientDetail from "./pages/cliente/detail/ClientDetail";
import ConditionIvaTypeForm from "./pages/tipo_condicion_iva/form";
import ConditionIvaTypeList from "./pages/tipo_condicion_iva/list";
import CategoryForm from "./pages/categoria/form";
import CategoryList from "./pages/categoria/list";
import PriceListList from "./pages/lista_precios/list";
import PriceListDetail from "./pages/lista_precios/detail/PriceListDetail";
import PriceListEdit from "./pages/lista_precios/form/PriceListEdit";
import PriceListForm from "./pages/lista_precios/form/PriceListForm";
import ClientPaymentList from "./pages/pago_cliente/list";
import ClientPaymentForm from "./pages/pago_cliente/form/ClientPaymentForm";
import ClientPaymentDetail from "./pages/pago_cliente/detail/ClientPaymentDetail";
import ProductForm from "./pages/producto/form/productForm";
import ProductsList from "./pages/producto/list";
import ProductDetail from "./pages/producto/detail";  
import SupplierList from "./pages/proveedor/list";
import SupplierDetail from "./pages/proveedor/detail/SupplierDetail";
import ProveedorForm from "./pages/proveedor/form/ProveedorForm";
import MarketList from "./pages/mercado/list";
import BankList from "./pages/banco";
import UnitTypeList from "./pages/tipo_unidad/list";
import ContainerTypeList from "./pages/tipo_contenedor/list";
import ExpenseTypeList from "./pages/tipo_gasto/list";
import CheckList from "./pages/cheque/list";
import CheckForm from "./pages/cheque/form/CheckForm";
import CheckDetail from "./pages/cheque/detail/CheckDetail";
import OwnCheckList from "./pages/cheque_propio/list";
import OwnCheckForm from "./pages/cheque_propio/form/OwnCheckForm";
import OwnCheckDetail from "./pages/cheque_propio/detail/OwnCheckDetail";
import MercadoForm from "./pages/mercado/form/MercadoForm";
import BillList from "./pages/factura/list";
import FacturaForm from "./pages/factura/form/FacturaForm";
import BillPrintView from "./pages/factura/print/PrintView";
import InvoicePrintView from "./pages/factura/invoice-print/InvoicePrintView";
import BuyList from "./pages/compra/list";
import CompraForm from "./pages/compra/form/CompraForm";
import BuyTypeSelection from "./pages/compra/create/BuyTypeSelection";
import CompraBulkForm from "./pages/compra/bulk/CompraBulkForm";
import CompraDetail from "./pages/compra/detail/CompraDetail";
import PurchasePaymentList from "./pages/pago_compra/list";
import PurchasePaymentForm from "./pages/pago_compra/form/PurchasePaymentForm";
import PurchasePaymentDetail from "./pages/pago_compra/detail/PurchasePaymentDetail";
import PurchasePaymentEdit from './pages/pago_compra/form/PurchasePaymentEdit';
import EmptyMovementList from "./pages/movimiento_vacio/list";
import EmptyMovementTypeSelection from "./pages/movimiento_vacio/create/EmptyMovementTypeSelection";
import { EMPTY_MOVEMENT_TYPE_CONFIG } from "./constants/emptyMovementTypes";
import EmptyMovementForm from "./pages/movimiento_vacio/form/EmptyMovementForm";
import EmptyMovementDetail from "./pages/movimiento_vacio/detail/EmptyMovementDetail";
import ClientReport from "./pages/reporte";
import UsersList from "./pages/usuario/list";
import UserDetail from "./pages/usuario/detail/UserDetail";
import AuditList from "./pages/auditoria/list";
import AuditChangeDetail from "./pages/auditoria/detail/AuditChangeDetail";
import Profile from "./pages/profile";
import Login from "./pages/authentication/Login";
import Register from "./pages/authentication/Register";
import PasswordResetRequest from "./pages/authentication/PasswordResetRequest";
import PasswordResetConfirm from "./pages/authentication/PasswordResetConfirm";
import RequireAuth from "./components/RequireAuth";
import TutorialLayout from "./components/TutorialLayout";
import RequireRole from "./components/RequireRole";


const router = createBrowserRouter([
  //! Sin header - Rutas de autenticación
  {
    path: '/login',
    element: <Login />,
  },
  {
    path: '/register',
    element: <Register />,
  },
  {
    path: '/password-reset',
    element: <PasswordResetRequest />,
  },
  {
    path: '/reset-password',
    element: <PasswordResetConfirm />,
  },
  //! Con sesión (si no hay sesión redirige a /login). TutorialLayout guarda el tutorial en curso para
  //! la app y para las vistas de impresión, así no se pierde al pasar de una a otra.
  {
    element: (
      <RequireAuth>
        <TutorialLayout />
      </RequireAuth>
    ),
    children: [
  //! Sin header - Impresión de comprobantes: fuera del layout de <App/> (sidebar +
  //! contenedor de altura fija con overflow-hidden) para que el contenido multi-hoja
  //! nunca quede recortado al imprimir.
  {
    path: '/bill/detail/:id',
    element: <BillPrintView />,
  },
  {
    path: '/bill/invoice/:id',
    element: <InvoicePrintView />,
  },
  //! Con header
  {
    path: '/',
    element: <App />,
    children: [
      {
        path: '/',
        element: <Home />
      },
      {
        path: '/expense', 
        element: <ExpenseList />
      },
      {
        path: '/expense/create',
        element: <ExpenseForm />
      },
      {
        path: '/expense/edit/:id',
        element: <ExpenseForm />
      },
      {
        path: '/expense/detail/:id',
        element: <ExpenseDetail />
      },
      {
        path: 'product',
        element: <ProductsList/>
      },
      {
        path: '/product/create',
        element: <ProductForm/>
      },
      {
        path: '/product/edit/:id',
        element: <ProductForm/>
      },
      {
        path: '/product/detail/:id',
        element: <ProductDetail/>
      },
      {
        path: '/client', 
        element: <ClientsList />
      },
      {
        path: '/client/create', 
        element: <ClientForm />
      },
      {
        path: '/client/edit/:id',
        element: <ClientForm />
      },
      {
        path: '/client/detail/:id',
        element: <ClientDetail />
      },
      {
        path: 'condition-iva-type/create', 
        element: <ConditionIvaTypeForm />
      },
      {
        path: 'condition-iva-type/edit/:id',
        element: <ConditionIvaTypeForm />
      },
      {
        path: 'condition-iva-type',
        element: <ConditionIvaTypeList />
      },
      {
        path: 'category/create',
        element: <CategoryForm />
      },
      {
        path: 'category/edit/:id',
        element: <CategoryForm />
      },
      {
        path: 'category',
        element: <CategoryList />
      },
      {
        path: 'price-list',
        element: <PriceListList />
      },
      {
        path: 'price-list/create',
        element: <PriceListForm />
      },
      {
        path: 'price-list/detail/:id',
        element: <PriceListDetail />
      },
      {
        path: 'price-list/edit/:id',
        element: <PriceListEdit />
      },
      {
        path: 'client-payment',
        element: <ClientPaymentList />
      },
      {
        path: 'client-payment/create',
        element: <ClientPaymentForm />
      },
      {
        path: 'client-payment/edit/:id',
        element: <ClientPaymentForm />
      },
      {
        path: 'client-payment/detail/:id',
        element: <ClientPaymentDetail />
      },
      {
        path: 'supplier',
        element: <SupplierList />,
      },
      {
        path: 'supplier/create',
        element: <ProveedorForm />,
      },
      {
        path: 'supplier/edit/:id',
        element: <ProveedorForm />,
      },
      {
        path: 'supplier/detail/:id',
        element: <SupplierDetail />,
      },
      {
        path: 'market',
        element: <MarketList />,
      },
      {
        path: 'unit-type',
        element: <UnitTypeList />,
      },
      {
        path: 'container-type',
        element: <ContainerTypeList />,
      },
      {
        path: 'expense-type',
        element: <ExpenseTypeList />,
      },
      {
        path: 'market/create',
        element: <MercadoForm />,
      },
      {
        path: 'market/edit/:id',
        element: <MercadoForm />,
      },
      {
        path: 'bill',
        element: <BillList />
      },
      {
        path: 'bill/create',
        element: <FacturaForm />
      },
      {
        path: 'bill/edit/:id',
        element: <FacturaForm />
      },
      {
        path: 'buy',
        element: <BuyList />,
      },
      {
        path: 'buy/create',
        element: <BuyTypeSelection />,
      },
      {
        path: 'buy/create/simple',
        element: <CompraForm />,
      },
      {
        path: 'buy/create/bulk',
        element: <CompraBulkForm />,
      },
      {
        path: 'buy/edit/:id',
        element: <CompraForm />,
      },
      {
        path: 'buy/detail/:id',
        element: <CompraDetail />,
      },
      {
        path: 'purchase-payment',
        element: <PurchasePaymentList />,
      },
      {
        // Un solo formulario para pagos de compras y a cuenta (DEV-150).
        path: 'purchase-payment/create',
        element: <PurchasePaymentForm />,
      },
      // Rutas de los dos formularios anteriores (DEV-141): llevan al formulario único.
      ...['purchase', 'on-account'].map((path) => ({
        path: `purchase-payment/create/${path}`,
        element: <Navigate to="/purchase-payment/create" replace />,
      })),
      {
        path: 'purchase-payment/detail/:id',
        element: <PurchasePaymentDetail />,
      },
      {
        path: 'purchase-payment/edit/:id',
        element: <PurchasePaymentEdit />,
      },
      {
        path: 'empty-movement',
        element: <EmptyMovementList />,
      },
      {
        path: 'empty-movement/create',
        element: <EmptyMovementTypeSelection />,
      },
      // Un formulario por tipo de movimiento (carga, devolución), con el tipo precargado.
      ...Object.entries(EMPTY_MOVEMENT_TYPE_CONFIG).map(([type, { path }]) => ({
        path: `empty-movement/create/${path}`,
        element: <EmptyMovementForm defaultType={type} />,
      })),
      {
        path: 'empty-movement/edit/:id',
        element: <EmptyMovementForm />,
      },
      {
        path: 'empty-movement/detail/:id',
        element: <EmptyMovementDetail />,
      },
      {
        path: 'bank',
        element: <BankList />,
      },
      {
        path: 'check',
        element: <CheckList />,
      },
      {
        path: 'check/create',
        element: <CheckForm />,
      },
      {
        path: 'check/edit/:id',
        element: <CheckForm />,
      },
      {
        path: 'check/detail/:id',
        element: <CheckDetail />,
      },
      {
        path: 'own-check',
        element: <OwnCheckList />,
      },
      {
        path: 'own-check/create',
        element: <OwnCheckForm />,
      },
      {
        path: 'own-check/edit/:id',
        element: <OwnCheckForm />,
      },
      {
        path: 'own-check/detail/:id',
        element: <OwnCheckDetail />,
      },
      {
        path: 'report',
        element: <ClientReport />,
      },
      {
        path: 'user',
        element: (
          <RequireRole roles={['superuser']}>
            <UsersList />
          </RequireRole>
        ),
      },
      {
        path: 'user/detail/:id',
        element: (
          <RequireRole roles={['superuser']}>
            <UserDetail />
          </RequireRole>
        ),
      },
      {
        path: 'audit',
        element: (
          <RequireRole roles={['superuser']}>
            <AuditList />
          </RequireRole>
        ),
      },
      {
        path: 'audit/detail/:entity/:recordId/:changeId',
        element: (
          <RequireRole roles={['superuser']}>
            <AuditChangeDetail />
          </RequireRole>
        ),
      },
      {
        path: '/profile',
        element: <Profile />,
      },
      {
        path: '/news',
        element: <NewsHistory />,
      },
      {
        path: '/tutorials',
        element: <TutorialList />,
      },
    ],
  },
    ],
  },
]);

// Renderizar el RouterProvider con las rutas definidas
// AuthProvider guarda el estado de autenticación (user) para toda la app
// ThemeModeProvider guarda la preferencia de tema (claro/oscuro) y persiste en localStorage.
// El theme de MUI acá es siempre claro: cubre login/register/recuperar contraseña,
// que deben verse siempre igual sin importar la preferencia guardada.
// El modo oscuro dinámico solo se aplica dentro del área autenticada (ver App.js).
ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <GoogleOAuthProvider clientId={process.env.REACT_APP_GOOGLE_CLIENT_ID || ''} locale="es">
      <ThemeModeProvider>
        <ThemeProvider theme={getTheme('light')}>
          <AuthProvider>
            <ToastProvider>
              <RouterProvider router={router} />
            </ToastProvider>
          </AuthProvider>
        </ThemeProvider>
      </ThemeModeProvider>
    </GoogleOAuthProvider>
  </React.StrictMode>
);