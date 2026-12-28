import HomeOutlinedIcon from '@mui/icons-material/HomeOutlined';
import PersonOutlineIcon from '@mui/icons-material/PersonOutline';
import ReceiptLongOutlinedIcon from '@mui/icons-material/ReceiptLongOutlined';
import PaymentsOutlinedIcon from '@mui/icons-material/PaymentsOutlined';
import PaymentOutlinedIcon from '@mui/icons-material/PaymentOutlined';
import LocalShippingOutlinedIcon from '@mui/icons-material/LocalShippingOutlined';
import ShoppingCartOutlinedIcon from '@mui/icons-material/ShoppingCartOutlined';
import Inventory2OutlinedIcon from '@mui/icons-material/Inventory2Outlined';
import AttachMoneyOutlinedIcon from '@mui/icons-material/AttachMoneyOutlined';
import ListAltOutlinedIcon from '@mui/icons-material/ListAltOutlined';
import MenuBookOutlinedIcon from '@mui/icons-material/MenuBookOutlined';
import DescriptionOutlinedIcon from '@mui/icons-material/DescriptionOutlined';
import StorefrontOutlinedIcon from '@mui/icons-material/StorefrontOutlined';
import AccountBalanceOutlinedIcon from '@mui/icons-material/AccountBalanceOutlined';
import LocalOfferOutlinedIcon from '@mui/icons-material/LocalOfferOutlined';
import BarChartOutlinedIcon from '@mui/icons-material/BarChartOutlined';
import AdminPanelSettingsOutlinedIcon from '@mui/icons-material/AdminPanelSettingsOutlined';
import ManageSearchOutlinedIcon from '@mui/icons-material/ManageSearchOutlined';
import SchoolOutlinedIcon from '@mui/icons-material/SchoolOutlined';
import StraightenOutlinedIcon from '@mui/icons-material/StraightenOutlined';
import ViewInArOutlinedIcon from '@mui/icons-material/ViewInArOutlined';
import ReceiptOutlinedIcon from '@mui/icons-material/ReceiptOutlined';

const iconSx = { fontSize: 20 };

export const headerOptions = [
  { text: 'Inicio', icon: <HomeOutlinedIcon sx={iconSx} />, path: '/' },
  {
    text: 'Clientes',
    icon: <PersonOutlineIcon sx={iconSx} />,
    path: '/client',
    children: [
      { text: 'Clientes', icon: <PersonOutlineIcon sx={iconSx} />, path: '/client' },
      { text: 'Facturación', icon: <ReceiptLongOutlinedIcon sx={iconSx} />, path: '/bill' },
      { text: 'Pagos de Clientes', icon: <PaymentsOutlinedIcon sx={iconSx} />, path: '/client-payment' },
      { text: 'Cheques', icon: <PaymentOutlinedIcon sx={iconSx} />, path: '/check' },
    ],
  },
  {
    text: 'Proveedores',
    icon: <LocalShippingOutlinedIcon sx={iconSx} />,
    path: '/supplier',
    children: [
      { text: 'Proveedores', icon: <LocalShippingOutlinedIcon sx={iconSx} />, path: '/supplier' },
      { text: 'Compras', icon: <ShoppingCartOutlinedIcon sx={iconSx} />, path: '/buy' },
      { text: 'Pagos de Compras', icon: <PaymentsOutlinedIcon sx={iconSx} />, path: '/purchase-payment' },
      { text: 'Vacíos', icon: <Inventory2OutlinedIcon sx={iconSx} />, path: '/empty-movement' },
      { text: 'Cheques emitidos', icon: <PaymentOutlinedIcon sx={iconSx} />, path: '/own-check' },
    ],
  },
  {
    text: 'Finanzas',
    icon: <AttachMoneyOutlinedIcon sx={iconSx} />,
    children: [
      { text: 'Gastos', icon: <AttachMoneyOutlinedIcon sx={iconSx} />, path: '/expense' },
      { text: 'Listas de Precios', icon: <ListAltOutlinedIcon sx={iconSx} />, path: '/price-list' },
    ],
  },
  {
    text: 'Catálogos',
    icon: <MenuBookOutlinedIcon sx={iconSx} />,
    children: [
      // `section` es un título dentro del grupo: agrupa los ítems que le siguen, no navega.
      { section: 'Productos' },
      { text: 'Productos', icon: <DescriptionOutlinedIcon sx={iconSx} />, path: '/product' },
      { text: 'Categorías', icon: <LocalOfferOutlinedIcon sx={iconSx} />, path: '/category' },
      { text: 'Tipos de unidad', icon: <StraightenOutlinedIcon sx={iconSx} />, path: '/unit-type' },
      { text: 'Tipos de contenedor', icon: <ViewInArOutlinedIcon sx={iconSx} />, path: '/container-type' },
      { section: 'Clientes y proveedores' },
      { text: 'Condiciones de IVA', icon: <DescriptionOutlinedIcon sx={iconSx} />, path: '/condition-iva-type' },
      { text: 'Bancos', icon: <AccountBalanceOutlinedIcon sx={iconSx} />, path: '/bank' },
      { text: 'Mercados', icon: <StorefrontOutlinedIcon sx={iconSx} />, path: '/market' },
      { section: 'Finanzas' },
      { text: 'Tipos de gasto', icon: <ReceiptOutlinedIcon sx={iconSx} />, path: '/expense-type' },
    ],
  },
  {
    text: 'Reportes',
    icon: <BarChartOutlinedIcon sx={iconSx} />,
    children: [
      { text: 'Clientes', icon: <PersonOutlineIcon sx={iconSx} />, path: '/report' },
    ],
  },
  {
    text: 'Usuarios',
    icon: <AdminPanelSettingsOutlinedIcon sx={iconSx} />,
    path: '/user',
    roles: ['superuser'],
  },
  // Auditoría de operaciones (DEV-156): quién y cuándo hizo cada cambio. Solo el socio.
  {
    text: 'Auditoría',
    icon: <ManageSearchOutlinedIcon sx={iconSx} />,
    path: '/audit',
    roles: ['superuser'],
  },
  // Guía de uso: `bottom` la ubica al pie del menú, separada de las secciones (DEV-138).
  { text: 'Tutoriales', icon: <SchoolOutlinedIcon sx={iconSx} />, path: '/tutorials', bottom: true },
];
