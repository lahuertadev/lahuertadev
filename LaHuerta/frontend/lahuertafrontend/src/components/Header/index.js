import * as React from 'react';
import { styled, useTheme } from '@mui/material/styles';
import useMediaQuery from '@mui/material/useMediaQuery';
import Box from '@mui/material/Box';
import MuiDrawer from '@mui/material/Drawer';
import MuiAppBar from '@mui/material/AppBar';
import Toolbar from '@mui/material/Toolbar';
import List from '@mui/material/List';
import CssBaseline from '@mui/material/CssBaseline';
import Typography from '@mui/material/Typography';
import Divider from '@mui/material/Divider';
import IconButton from '@mui/material/IconButton';
import MenuOpenIcon from '@mui/icons-material/MenuOpen';
import AccountCircle from '@mui/icons-material/AccountCircleOutlined';
import Avatar from '@mui/material/Avatar';
import Menu from '@mui/material/Menu';
import MenuItem from '@mui/material/MenuItem';
import ListItemIcon from '@mui/material/ListItemIcon';
import PersonIcon from '@mui/icons-material/PersonOutline';
import LogoutIcon from '@mui/icons-material/Logout';
import DarkModeOutlinedIcon from '@mui/icons-material/DarkModeOutlined';
import LightModeOutlinedIcon from '@mui/icons-material/LightModeOutlined';
import Collapse from '@mui/material/Collapse';
import ListItem from '@mui/material/ListItem';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemText from '@mui/material/ListItemText';
import ExpandLess from '@mui/icons-material/ExpandLess';
import ExpandMore from '@mui/icons-material/ExpandMore';
import { useNavigate, useLocation } from 'react-router-dom';
import axios from 'axios';
import { authLogoutUrl } from '../../constants/urls';
import { useCsrfToken } from '../../hooks/useCsrfToken';
import { useAuth } from '../../context/AuthContext';
import { useThemeMode } from '../../context/ThemeModeContext';
import { ROLE_CONFIG } from '../../constants/roles';
// Logo sobre un círculo blanco para que se vea igual en tema claro y oscuro.
import logoLaHuerta from '../../assets/logo-lahuerta-fondo-blanco.png';

const drawerWidth = 240;

const openedMixin = (theme) => ({
  width: drawerWidth,
  transition: theme.transitions.create('width', {
    easing: theme.transitions.easing.sharp,
    duration: theme.transitions.duration.enteringScreen,
  }),
  overflowX: 'hidden',
});

const closedMixin = (theme) => ({
  transition: theme.transitions.create('width', {
    easing: theme.transitions.easing.sharp,
    duration: theme.transitions.duration.leavingScreen,
  }),
  overflowX: 'hidden',
  width: `calc(${theme.spacing(7)} + 1px)`,
  [theme.breakpoints.up('sm')]: {
    width: `calc(${theme.spacing(8)} + 1px)`,
  },
});

const DrawerHeader = styled('div')(({ theme }) => ({
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'flex-end',
  padding: theme.spacing(0, 1),
  ...theme.mixins.toolbar,
}));

const AppBar = styled(MuiAppBar, {
  shouldForwardProp: (prop) => prop !== 'open',
})(({ theme }) => ({
  zIndex: theme.zIndex.drawer + 1,
  // Mismo color que el menú lateral y el footer: un solo marco alrededor del contenido.
  backgroundColor: 'var(--color-surface-low)',
  // En modo oscuro MUI suma una capa blanca semitransparente según la elevación, que lo aclaraba.
  backgroundImage: 'none',
  color: 'var(--color-on-surface)',
  borderBottom: '1px solid var(--color-border-subtle)',
  boxShadow: '0 1px 3px rgba(0,0,0,0.08)',
  transition: theme.transitions.create(['width', 'margin'], {
    easing: theme.transitions.easing.sharp,
    duration: theme.transitions.duration.leavingScreen,
  }),
  variants: [
    {
      props: ({ open }) => open,
      style: {
        marginLeft: drawerWidth,
        width: `calc(100% - ${drawerWidth}px)`,
        transition: theme.transitions.create(['width', 'margin'], {
          easing: theme.transitions.easing.sharp,
          duration: theme.transitions.duration.enteringScreen,
        }),
      },
    },
  ],
}));

const Drawer = styled(MuiDrawer, { shouldForwardProp: (prop) => prop !== 'open' })(
  ({ theme }) => ({
    width: drawerWidth,
    flexShrink: 0,
    whiteSpace: 'nowrap',
    boxSizing: 'border-box',
    '& .MuiDrawer-paper': {
      backgroundColor: 'var(--color-surface-low)',
      borderRight: '1px solid var(--color-border-subtle)',
      scrollbarColor: 'var(--color-border-subtle) transparent',
      scrollbarWidth: 'thin',
      '&::-webkit-scrollbar': { width: '8px' },
      '&::-webkit-scrollbar-track': { background: 'transparent' },
      '&::-webkit-scrollbar-thumb': {
        backgroundColor: 'var(--color-border-subtle)',
        borderRadius: '4px',
      },
      '&::-webkit-scrollbar-thumb:hover': {
        backgroundColor: 'var(--color-on-surface-muted)',
      },
    },
    variants: [
      {
        props: ({ open }) => open,
        style: {
          ...openedMixin(theme),
          '& .MuiDrawer-paper': {
            ...openedMixin(theme),
            backgroundColor: 'var(--color-surface-low)',
            borderRight: '1px solid var(--color-border-subtle)',
          },
        },
      },
      {
        props: ({ open }) => !open,
        style: {
          ...closedMixin(theme),
          '& .MuiDrawer-paper': {
            ...closedMixin(theme),
            backgroundColor: 'var(--color-surface-low)',
            borderRight: '1px solid var(--color-border-subtle)',
          },
        },
      },
    ],
  }),
);

const BLUE = '#4a7bc4';

const isPathActive = (path, currentPath) => {
  if (!path) return false;
  if (path === '/') return currentPath === '/';
  // Por segmento completo: '/client' marca '/client/detail/3' pero no '/client-payment'.
  const base = path.endsWith('/') ? path.slice(0, -1) : path;
  return currentPath === base || currentPath.startsWith(`${base}/`);
};

export default function MiniDrawer({title, menuOptions, open, onOpenChange}) {
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('sm'));
  const location = useLocation();
  const setOpen = onOpenChange;
  const [anchorEl, setAnchorEl] = React.useState(null);
  const csrfToken = useCsrfToken();
  const navigate = useNavigate();
  const { clearUser, user } = useAuth();
  const { mode, toggleMode } = useThemeMode();

  // Auto-expande el grupo cuyo hijo está activo
  const initialOpenGroups = React.useMemo(() => {
    const groups = {};
    menuOptions.forEach((item) => {
      if (Array.isArray(item.children)) {
        const hasActiveChild = item.children.some(c => isPathActive(c.path, location.pathname));
        if (hasActiveChild) groups[item.text] = true;
      }
    });
    return groups;
  }, []);
  const [openGroups, setOpenGroups] = React.useState(initialOpenGroups);

  const handleDrawerOpen = () => {
    setOpen(true);
  };

  const handleDrawerClose = () => {
    setOpen(false);
  };

  // En web el menú mantiene el estado que eligió el usuario (abierto o cerrado) al navegar.
  // En mobile se cierra siempre al elegir una opción: no tiene sentido dejarlo tapando la pantalla.
  const handleNavigate = (path) => {
    if (!path) return;
    if (isMobile) handleDrawerClose();
    navigate(path);
  };

  const toggleGroup = (groupText) => {
    setOpenGroups((prev) => ({ ...prev, [groupText]: !prev[groupText] }));
  };

  // Manejo del menú de usuario
  const handleUserMenuOpen = (event) => {
    setAnchorEl(event.currentTarget);
  };

  const handleUserMenuClose = () => {
    setAnchorEl(null);
  };

  const handleProfileClick = () => {
    handleUserMenuClose();
    navigate('/profile');
  };

  const handleToggleTheme = () => {
    handleUserMenuClose();
    toggleMode();
  };

  const handleLogout = async () => {
    handleUserMenuClose();
    try {
      await axios.post(
        authLogoutUrl,
        {},
        {
          withCredentials: true,
          headers: {
            'X-CSRFToken': csrfToken,
          },
        }
      );
      clearUser();
      navigate('/login');
    } catch (err) {
      console.error('Error al cerrar sesión:', err);
      clearUser();
      navigate('/login');
    }
  };

  // Un ítem del menú: grupo desplegable o enlace directo.
  const renderMenuOption = (item, { minHeight = 50 } = {}) => {
    const isGroup = Array.isArray(item.children) && item.children.length > 0;
    const isGroupOpen = Boolean(openGroups[item.text]);
    const groupHasActiveChild = isGroup && item.children.some(c => isPathActive(c.path, location.pathname));
    const groupHasSections = isGroup && item.children.some(c => c.section);
    const itemActive = !isGroup && isPathActive(item.path, location.pathname);

    const itemSx = (active) => ({
      minHeight,
      px: 1.5,
      mx: 1,
      borderRadius: '8px',
      color: active ? BLUE : 'var(--color-on-surface-muted)',
      backgroundColor: active ? `rgba(74,123,196,0.10)` : 'transparent',
      // Solo con mouse: en pantallas táctiles el hover queda pegado en el último ítem tocado
      // y parece seleccionado (ej. "Finanzas" marcado estando en Pagos de Clientes).
      '@media (hover: hover)': { '&:hover': { backgroundColor: `rgba(74,123,196,0.08)`, color: BLUE } },
      justifyContent: open ? 'initial' : 'center',
    });

    if (isGroup) {
      const groupClickHandler = item.path
        ? () => handleNavigate(item.path)
        : () => toggleGroup(item.text);

      return (
        <React.Fragment key={item.text}>
          <ListItem disablePadding sx={{ display: 'block' }}>
            <ListItemButton
              onClick={groupClickHandler}
              sx={itemSx(groupHasActiveChild)}
            >
              <ListItemIcon
                sx={[
                  { minWidth: 0, justifyContent: 'center', color: 'inherit' },
                  open ? { mr: 3 } : { mr: 'auto' },
                ]}
              >
                {item.icon}
              </ListItemIcon>
              <ListItemText
                primary={item.text}
                primaryTypographyProps={{ fontSize: '0.875rem', fontWeight: 600 }}
                sx={[open ? { opacity: 1 } : { opacity: 0 }]}
              />
              {open ? (
                <IconButton
                  size="small"
                  onClick={(e) => { e.stopPropagation(); toggleGroup(item.text); }}
                  sx={{ color: 'inherit', p: 0.5 }}
                >
                  {isGroupOpen ? <ExpandLess /> : <ExpandMore />}
                </IconButton>
              ) : null}
            </ListItemButton>
          </ListItem>

          <Collapse in={isGroupOpen && open} timeout="auto" unmountOnExit>
            <List component="div" disablePadding sx={{ ml: 1, pl: 1, borderLeft: '1px solid rgba(74,123,196,0.15)' }}>
              {item.children.map((child) => {
                // Título de sección dentro del grupo (ej. "Productos" en Catálogos): solo texto, no navega.
                if (child.section) {
                  return (
                    <ListItem key={`section-${child.section}`} disablePadding sx={{ display: 'block', pl: 3, pr: 2, pt: 1.5, pb: 0.5 }}>
                      <span className="block text-[0.6875rem] font-bold uppercase tracking-wider text-on-surface">
                        {child.section}
                      </span>
                    </ListItem>
                  );
                }
                const childActive = isPathActive(child.path, location.pathname);
                return (
                  <ListItem key={child.text} disablePadding sx={{ display: 'block' }}>
                    <ListItemButton
                      onClick={() => handleNavigate(child.path)}
                      sx={{
                        minHeight: 40,
                        // Con secciones, los ítems van un nivel más adentro que su título.
                        pl: groupHasSections ? 5 : 3,
                        pr: 2,
                        mx: 1,
                        borderRadius: '8px',
                        color: childActive ? BLUE : 'var(--color-on-surface-muted)',
                        backgroundColor: childActive ? 'rgba(74,123,196,0.06)' : 'transparent',
                        fontWeight: childActive ? 600 : 400,
                        '@media (hover: hover)': { '&:hover': { backgroundColor: 'rgba(74,123,196,0.06)', color: BLUE } },
                      }}
                    >
                      <ListItemText
                        primary={child.text}
                        primaryTypographyProps={{ fontSize: '0.875rem', fontWeight: childActive ? 600 : 400 }}
                      />
                    </ListItemButton>
                  </ListItem>
                );
              })}
            </List>
          </Collapse>
        </React.Fragment>
      );
    }

    return (
      <ListItem key={item.text} disablePadding sx={{ display: 'block' }}>
        <ListItemButton
          onClick={() => handleNavigate(item.path)}
          sx={itemSx(itemActive)}
        >
          <ListItemIcon
            sx={[
              { minWidth: 0, justifyContent: 'center', color: 'inherit' },
              open ? { mr: 3 } : { mr: 'auto' },
            ]}
          >
            {item.icon}
          </ListItemIcon>
          <ListItemText
            primary={item.text}
            primaryTypographyProps={{ fontSize: '0.875rem', fontWeight: 600 }}
            sx={[open ? { opacity: 1 } : { opacity: 0 }]}
          />
        </ListItemButton>
      </ListItem>
    );
  };

  const drawerMenuContent = (
    <>
      <DrawerHeader>
        <IconButton onClick={handleDrawerClose} aria-label="Cerrar menú" sx={{ color: 'var(--color-on-surface-muted)' }}>
          {/* Tres líneas con flecha "<": cerrar el menú */}
          <MenuOpenIcon sx={theme.direction === 'rtl' ? { transform: 'scaleX(-1)' } : undefined} />
        </IconButton>
      </DrawerHeader>
      <Divider />
      <List>
        {menuOptions.filter((item) => !item.bottom).map(renderMenuOption)}
      </List>
      {/* Ítems con `bottom` (ej. Tutoriales): al pie del menú, separados del resto y con el mismo
          alto que el Footer (py-4 + contenido + borde = 58px), así las dos líneas quedan alineadas. */}
      {menuOptions.some((item) => item.bottom) && (
        <List
          disablePadding
          sx={{
            mt: 'auto',
            height: 58,
            flexShrink: 0,
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
            borderTop: '1px solid var(--color-border-subtle)',
          }}
        >
          {menuOptions.filter((item) => item.bottom).map((item) => renderMenuOption(item, { minHeight: 44 }))}
        </List>
      )}
    </>
  );

  return (
    <Box sx={{ display: 'flex' }}>
      <CssBaseline />
      <AppBar position="fixed" open={!isMobile && open}>
        <Toolbar>
          <IconButton
            aria-label="open drawer"
            onClick={handleDrawerOpen}
            edge="start"
            sx={[
              { marginRight: 2, color: 'var(--color-on-surface-muted)' },
              open && { display: 'none' },
            ]}
          >
            {/* Tres líneas con flecha ">": abrir el menú (mismo ícono que cerrar, espejado) */}
            <MenuOpenIcon sx={theme.direction === 'rtl' ? undefined : { transform: 'scaleX(-1)' }} />
          </IconButton>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, flexGrow: 1 }}>
            {/* Logo + título llevan al Inicio */}
            <Box
              component="button"
              type="button"
              aria-label="Ir al inicio"
              onClick={() => handleNavigate('/')}
              sx={{
                display: 'flex',
                alignItems: 'center',
                gap: 1.5,
                minWidth: 0,
                p: 0,
                border: 0,
                background: 'none',
                color: 'inherit',
                borderRadius: 2,
                cursor: 'pointer',
                '& img': { transition: 'transform 0.2s ease' },
                '& .MuiTypography-root': { transition: 'color 0.2s ease' },
                '&:hover img': { transform: 'scale(1.05)' },
                '&:hover .MuiTypography-root': { color: 'var(--color-accent)' },
                '&:focus-visible': { outline: '2px solid var(--color-accent)', outlineOffset: 2 },
              }}
            >
              <img
                src={logoLaHuerta}
                alt=""
                // Borde y sombra suaves: en tema claro marcan el círculo blanco contra el fondo blanco.
                style={{
                  height: 40,
                  width: 40,
                  objectFit: 'contain',
                  borderRadius: '50%',
                  border: '1px solid var(--color-border-subtle)',
                  boxShadow: '0 1px 3px rgba(0, 0, 0, 0.12)',
                }}
              />
              <Typography variant="h6" noWrap component="span" sx={{ fontWeight: 700 }}>
                {title}
              </Typography>
            </Box>
          </Box>
          {/* Info de usuario + menú desplegable */}
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
            {user && (
              <Box sx={{ textAlign: 'right' }}>
                <Typography variant="body2" sx={{ fontWeight: 600, lineHeight: 1.2, color: 'inherit' }}>
                  {(isMobile
                    ? user.first_name
                    : [user.first_name, user.last_name].filter(Boolean).join(' ')
                  ) || user.email}
                </Typography>
                <Box
                  component="span"
                  sx={{
                    display: 'inline-block',
                    mt: 0.4,
                    px: 1.1,
                    py: 0.15,
                    borderRadius: '999px',
                    fontSize: '0.6875rem',
                    fontWeight: 600,
                    lineHeight: '16px',
                    backgroundColor: (ROLE_CONFIG[user.role] || {}).bg || 'var(--color-surface-low)',
                    color: (ROLE_CONFIG[user.role] || {}).color || 'var(--color-on-surface-muted)',
                  }}
                >
                  {(ROLE_CONFIG[user.role] || {}).label || user.role}
                </Box>
              </Box>
            )}
            <IconButton
              size="large"
              edge="end"
              aria-label="account of current user"
              aria-controls="user-menu"
              aria-haspopup="true"
              onClick={handleUserMenuOpen}
              sx={{ color: 'var(--color-on-surface-muted)' }}
            >
              {user?.avatar ? (
                <Avatar src={user.avatar} sx={{ width: 32, height: 32 }} />
              ) : (
                <AccountCircle />
              )}
            </IconButton>
          </Box>
          <Menu
            id="user-menu"
            anchorEl={anchorEl}
            open={Boolean(anchorEl)}
            onClose={handleUserMenuClose}
            anchorOrigin={{
              vertical: 'bottom',
              horizontal: 'right',
            }}
            transformOrigin={{
              vertical: 'top',
              horizontal: 'right',
            }}
            slotProps={{
              paper: {
                sx: {
                  minWidth: 220,
                  mt: 1,
                  borderRadius: '10px',
                  backgroundColor: 'var(--color-surface-card)',
                  color: 'var(--color-on-surface)',
                },
              },
            }}
          >
            {user && (
              <Box sx={{ px: 2, py: 1.25 }}>
                <Typography variant="body2" sx={{ fontWeight: 600, lineHeight: 1.3 }}>
                  {[user.first_name, user.last_name].filter(Boolean).join(' ') || user.email}
                </Typography>
                {user.email && (
                  <Typography variant="caption" sx={{ color: 'var(--color-on-surface-muted)' }}>
                    {user.email}
                  </Typography>
                )}
              </Box>
            )}
            <Divider />
            <MenuItem onClick={handleProfileClick} sx={{ py: 1 }}>
              <ListItemIcon>
                <PersonIcon fontSize="small" />
              </ListItemIcon>
              Perfil
            </MenuItem>
            <MenuItem onClick={handleToggleTheme} sx={{ py: 1 }}>
              <ListItemIcon>
                {mode === 'dark' ? <DarkModeOutlinedIcon fontSize="small" /> : <LightModeOutlinedIcon fontSize="small" />}
              </ListItemIcon>
              Cambiar tema
            </MenuItem>
            <Divider />
            <MenuItem onClick={handleLogout} sx={{ py: 1 }}>
              <ListItemIcon>
                <LogoutIcon fontSize="small" />
              </ListItemIcon>
              Cerrar Sesión
            </MenuItem>
          </Menu>
        </Toolbar>
      </AppBar>
      {isMobile ? (
        <MuiDrawer
          variant="temporary"
          open={open}
          onClose={handleDrawerClose}
          ModalProps={{ keepMounted: true }}
          sx={{
            '& .MuiDrawer-paper': {
              width: drawerWidth,
              boxSizing: 'border-box',
              backgroundColor: 'var(--color-surface-low)',
              borderRight: '1px solid var(--color-border-subtle)',
              scrollbarColor: 'var(--color-border-subtle) transparent',
              scrollbarWidth: 'thin',
              '&::-webkit-scrollbar': { width: '8px' },
              '&::-webkit-scrollbar-track': { background: 'transparent' },
              '&::-webkit-scrollbar-thumb': {
                backgroundColor: 'var(--color-border-subtle)',
                borderRadius: '4px',
              },
              '&::-webkit-scrollbar-thumb:hover': {
                backgroundColor: 'var(--color-on-surface-muted)',
              },
            },
          }}
        >
          {drawerMenuContent}
        </MuiDrawer>
      ) : (
        <Drawer variant="permanent" open={open}>
          {drawerMenuContent}
        </Drawer>
      )}
      <Box component="main" sx={{ flexGrow: 1, p: 3 }}>
        <DrawerHeader />
      </Box>
    </Box>
  );
}