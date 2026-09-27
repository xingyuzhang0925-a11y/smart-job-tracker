import { Button, Input, Modal, Select, Space, Table, Tag } from "antd";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api";
import AppForm from "../components/AppForm";
import type { Application, StatusItem } from "../types";

export default function Applications() {
  const nav = useNavigate();
  const [rows, setRows] = useState<Application[]>([]);
  const [meta, setMeta] = useState<any>({ statuses: [], sources: [], cities: [] });
  const [q, setQ] = useState("");
  const [status, setStatus] = useState<string>();
  const [city, setCity] = useState<string>();
  const [source, setSource] = useState<string>();
  const [sort, setSort] = useState("updated");
  const [open, setOpen] = useState(false);

  const load = async () => {
    const [m, a] = await Promise.all([
      api.get("/meta"),
      api.get("/applications", { params: { q, status, city, source, sort } }),
    ]);
    setMeta(m.data);
    setRows(a.data);
  };
  useEffect(() => { load(); }, [q, status, city, source, sort]);

  return (
    <div>
      <div className="page-title">
        <div>
          <h2>申请列表</h2>
          <p>筛选、排序、进入详情或导出备份</p>
        </div>
        <Space>
          <Button onClick={() => downloadExport("csv")}>导出 CSV</Button>
          <Button onClick={() => downloadExport("xlsx")}>导出 Excel</Button>
          <Button type="primary" onClick={() => setOpen(true)}>新增投递</Button>
        </Space>
      </div>
      <Space wrap style={{ marginBottom: 12 }}>
        <Input.Search placeholder="公司 / 岗位 / 备注" allowClear onSearch={setQ} style={{ width: 240 }} />
        <Select allowClear placeholder="状态" style={{ width: 140 }} value={status} onChange={setStatus}
          options={meta.statuses.map((x: StatusItem) => ({ value: x.value, label: x.label }))} />
        <Select allowClear placeholder="城市" style={{ width: 140 }} value={city} onChange={setCity}
          options={meta.cities.map((x: string) => ({ value: x, label: x }))} />
        <Select allowClear placeholder="渠道" style={{ width: 140 }} value={source} onChange={setSource}
          options={meta.sources.map((x: string) => ({ value: x, label: x }))} />
        <Select value={sort} onChange={setSort} style={{ width: 140 }}
          options={[{ value: "updated", label: "最近更新" }, { value: "applied", label: "投递时间" }, { value: "match", label: "匹配分" }]} />
      </Space>
      <Table
        rowKey="id"
        dataSource={rows}
        onRow={(r) => ({ onClick: () => nav(`/applications/${r.id}`), style: { cursor: "pointer" } })}
        columns={[
          { title: "公司", dataIndex: "company" },
          { title: "岗位", dataIndex: "position" },
          { title: "城市", dataIndex: "city" },
          { title: "渠道", dataIndex: "source" },
          {
            title: "状态",
            dataIndex: "status",
            render: (v) => meta.statuses.find((x: StatusItem) => x.value === v)?.label || v,
          },
          { title: "匹配分", dataIndex: "match_score", render: (v) => v != null ? <Tag color="blue">{v}</Tag> : "-" },
          { title: "薪资", render: (_, r) => r.salary_min ? `${r.salary_min / 1000}-${r.salary_max ? r.salary_max / 1000 : "?"}k` : "-" },
        ]}
      />
      <Modal title="新增投递" open={open} onCancel={() => setOpen(false)} footer={null} width={720} destroyOnClose>
        <AppForm onOk={() => { setOpen(false); load(); }} />
      </Modal>
    </div>
  );
}

async function downloadExport(fmt: string) {
  const res = await api.get(`/applications/export?fmt=${fmt}`, { responseType: "blob" });
  const url = URL.createObjectURL(res.data);
  const a = document.createElement("a");
  a.href = url;
  a.download = fmt === "xlsx" ? "applications.xlsx" : "applications.csv";
  a.click();
  URL.revokeObjectURL(url);
}
