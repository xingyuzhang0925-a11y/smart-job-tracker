import { Button, Form, Input, message } from "antd";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";

export default function Login() {
  const { login } = useAuth();
  const nav = useNavigate();

  return (
    <div className="auth-wrap">
      <div className="auth-card">
        <h1>智能求职申请追踪</h1>
        <div className="sub">登录后管理投递、面试、Offer 与数据洞察</div>
        <Form
          layout="vertical"
          onFinish={async (v) => {
            try {
              await login(v.username, v.password);
              nav("/");
            } catch (e: any) {
              message.error(e.response?.data?.detail || "登录失败");
            }
          }}
        >
          <Form.Item name="username" label="用户名" rules={[{ required: true }]}>
            <Input placeholder="demo" />
          </Form.Item>
          <Form.Item name="password" label="密码" rules={[{ required: true }]}>
            <Input.Password placeholder="demo1234" />
          </Form.Item>
          <Button type="primary" htmlType="submit" block>
            登录
          </Button>
        </Form>
        <div style={{ marginTop: 16 }}>
          还没有账号？<Link to="/register">立即注册</Link>
        </div>
      </div>
    </div>
  );
}
