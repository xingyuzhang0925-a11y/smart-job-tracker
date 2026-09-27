import { DndContext, type DragEndEvent } from "@dnd-kit/core";
import { useDroppable } from "@dnd-kit/core";
import { useDraggable } from "@dnd-kit/core";
import { Button, Modal, Tag, message } from "antd";
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api";
import type { Application, StatusItem } from "../types";
import AppForm from "../components/AppForm";

function CardItem({ item }: { item: Application }) {
  const nav = useNavigate();
  const { attributes, listeners, setNodeRef, transform } = useDraggable({ id: String(item.id) });
  const style = transform ? { transform: `translate3d(${transform.x}px, ${transform.y}px, 0)` } : undefined;
  return (
    <div ref={setNodeRef} style={style} className="kanban-card" {...listeners} {...attributes} onDoubleClick={() => nav(`/applications/${item.id}`)}>
      <b>{item.company}</b>
      <div>{item.position}</div>
      <div className="meta">
        {item.city || "未填城市"} · {item.source}
        {item.match_score != null && <Tag color="blue" style={{ marginLeft: 6 }}>{item.match_score}</Tag>}
      </div>
    </div>
  );
}

function Column({ status, items }: { status: StatusItem; items: Application[] }) {
  const { setNodeRef } = useDroppable({ id: status.value });
  return (
    <div className="kanban-col" ref={setNodeRef}>
      <h4>{status.label}<span>{items.length}</span></h4>
      {items.map((item) => <CardItem key={item.id} item={item} />)}
    </div>
  );
}

export default function Kanban() {
  const [statuses, setStatuses] = useState<StatusItem[]>([]);
  const [apps, setApps] = useState<Application[]>([]);
  const [open, setOpen] = useState(false);

  const load = async () => {
    const [m, a] = await Promise.all([api.get("/meta"), api.get("/applications")]);
    setStatuses(m.data.statuses);
    setApps(a.data);
  };
  useEffect(() => { load(); }, []);

  const grouped = useMemo(() => {
    const map: Record<string, Application[]> = {};
    for (const s of statuses) map[s.value] = [];
    for (const app of apps) (map[app.status] ||= []).push(app);
    return map;
  }, [apps, statuses]);

  const onDragEnd = async (e: DragEndEvent) => {
    const status = e.over?.id ? String(e.over.id) : "";
    const id = Number(e.active.id);
    if (!status || !id) return;
    const current = apps.find((x) => x.id === id);
    if (!current || current.status === status) return;
    await api.put(`/applications/${id}`, { status });
    message.success("状态已更新");
    load();
  };

  return (
    <div>
      <div className="page-title">
        <div>
          <h2>申请看板</h2>
          <p>拖拽卡片即可改状态，双击进入详情</p>
        </div>
        <Button type="primary" onClick={() => setOpen(true)}>新增投递</Button>
      </div>
      <DndContext onDragEnd={onDragEnd}>
        <div className="kanban-board">
          {statuses.map((s) => <Column key={s.value} status={s} items={grouped[s.value] || []} />)}
        </div>
      </DndContext>
      <Modal title="新增投递" open={open} onCancel={() => setOpen(false)} footer={null} width={720} destroyOnClose>
        <AppForm onOk={() => { setOpen(false); load(); }} />
      </Modal>
    </div>
  );
}
