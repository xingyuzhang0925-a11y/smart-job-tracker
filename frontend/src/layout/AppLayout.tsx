import {
  AppstoreOutlined,
  BarChartOutlined,
  CalendarOutlined,
  DashboardOutlined,
  FileTextOutlined,
  RobotOutlined,
  SettingOutlined,
  UnorderedListOutlined,
} from "@ant-design/icons";
import { Avatar, Dropdown, Layout, Menu } from "antd";
import { Outlet, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";

const items = [
  { key: "/", icon: <DashboardOutlined />, label: "工作台" },
  { key: "/kanban", icon: <AppstoreOutlined />, label: "申请看板" },
  { key: "/applications", icon: <UnorderedListOutlined />, label: "申请列表" },
  { key: "/calendar", icon: <CalendarOutlined />, label: "面试日历" },
  { key: "/resumes", icon: <FileTextOutlined />, label: "简历库" },
  { key: "/analytics", icon: <BarChartOutlined />, label: "数据分析" },
  { key: "/assistant", icon: <RobotOutlined />, label: "智能助手" },
  { key: "/settings", icon: <SettingOutlined />, label: "设置" },
];

export default function AppLayout() {
  const nav = useNavigate();
  const loc = useLocation();
  const { user, logout } = useAuth();
  const selected = items.find((x) => x.key !== "/" && loc.pathname.startsWith(x.key))?.key || "/";

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Layout.Sider width={220} theme="dark" breakpoint="lg">
        <div style={{ padding: "20px 18px 12px", color: "#fff", fontWeight: 700, fontSize: 16 }}>
          智能求职追踪
        </div>
        <Menu
          theme="dark"
          selectedKeys={[selected]}
          items={items}
          onClick={({ key }) => nav(key)}
        />
      </Layout.Sider>
      <Layout>
        <Layout.Header style={{ background: "#fff", display: "flex", justifyContent: "flex-end", alignItems: "center", padding: "0 24px" }}>
          <Dropdown
            menu={{
              items: [
                { key: "settings", label: "账号设置", onClick: () => nav("/settings") },
                { key: "out", label: "退出登录", onClick: logout },
              ],
            }}
          >
            <span style={{ cursor: "pointer", display: "flex", alignItems: "center", gap: 8 }}>
              <Avatar style={{ background: "#1f6feb" }}>{(user?.display_name || user?.username || "U")[0]}</Avatar>
              {user?.display_name || user?.username}
            </span>
          </Dropdown>
        </Layout.Header>
        <Layout.Content style={{ padding: 24 }}>
          <Outlet />
        </Layout.Content>
      </Layout>
    </Layout>
  );
}
