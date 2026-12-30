const BASE = "http://" + location.hostname + ":8000";

let currentRole = "student";

function applyRole(role) {
  currentRole = role;

  document.querySelectorAll("#roleBar .role-btn").forEach(b => {
    b.classList.toggle("active", b.dataset.role === role);
  });

  document.querySelectorAll("[data-admin-only]").forEach(el => {
    el.style.display = role === "admin" ? "" : "none";
  });

  const navBtns = document.querySelectorAll("#navBar .nav-btn");
  navBtns.forEach(b => {
    const roles = (b.dataset.roles || "").split(",");
    b.style.display = roles.includes(role) ? "" : "none";
  });

  const activeNav = document.querySelector("#navBar .nav-btn.active");
  const activeAllowed = activeNav && (activeNav.dataset.roles || "").split(",").includes(role);
  if (!activeAllowed) {
    const firstVisible = Array.from(navBtns).find(b => b.style.display !== "none");
    if (firstVisible) showPanel(firstVisible.dataset.panel);
  }
}

function showPanel(panelName) {
  document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
  const panel = document.getElementById("panel-" + panelName);
  if (panel) panel.classList.add("active");

  document.querySelectorAll("#navBar .nav-btn").forEach(b => {
    b.classList.toggle("active", b.dataset.panel === panelName);
  });
}

document.querySelectorAll("#roleBar .role-btn").forEach(btn => {
  btn.addEventListener("click", () => applyRole(btn.dataset.role));
});

document.querySelectorAll("#navBar .nav-btn").forEach(btn => {
  btn.addEventListener("click", () => showPanel(btn.dataset.panel));
});

function show(id, data) {
  document.getElementById(id).textContent = JSON.stringify(data, null, 2);
}

function summary(id, text, ok) {
  const el = document.getElementById(id);
  el.textContent = text;
  el.className = "summary " + (ok === undefined ? "" : ok ? "ok" : "error");
}

async function api(path, options) {
  const r = await fetch(BASE + path, options);
  return r.json();
}

// ---------- 编号 ----------
async function newGroupId() {
  const d = await api("/api/ids/group");
  document.getElementById("groupId").value = d.id;
}

async function newOrderId() {
  const d = await api("/api/ids/order");
  document.getElementById("statusOrderId").value = d.id;
  document.getElementById("deliverOrderId").value = d.id;
}

async function newTaskId() {
  const d = await api("/api/ids/task");
  document.getElementById("taskIdCreate").value = d.id;
  document.getElementById("taskId").value = d.id;
  document.getElementById("reassignTaskId").value = d.id;
}

async function newTaskOrderId() {
  const d = await api("/api/ids/order");
  document.getElementById("taskOrderId").value = d.id;
}

// ---------- 分时菜单 ----------
async function buildWeek() {
  if (!confirm("将重置本周菜单及库存，确定继续？")) return;
  const d = await api("/api/menu/build-week", {method: "POST"});
  if (d.ok) {
    summary("menuDesc", `已重置本周菜单，共 ${d.count} 天`, true);
    await loadWeekMenu();
  } else {
    summary("menuDesc", d.msg || "生成失败", false);
  }
}

async function loadWeekMenu() {
  const weekday = document.getElementById("weekdaySelect").value;
  const d = await api("/api/menu/week/" + encodeURIComponent(weekday));
  const box = document.getElementById("menu");

  if (!d.ok) {
    summary("menuDesc", d.msg, false);
    box.innerHTML = "";
    return;
  }

  summary(
    "menuDesc",
    `${d.weekday}（${d.supplyDate}）${d.slotName} ${d.timeSlot}`,
    true
  );

  box.innerHTML = d.dishes.map(x => `
    <div class="menu-item">
      <div>
        <strong>${x.name}</strong>
        <span class="sub">${x.dishId} · 单价 ￥${x.price}</span>
      </div>
      <div class="menu-right">
        <span>总量 ${x.totalQty}</span>
        <span>已售 ${x.soldQty}</span>
        <span>余量 ${x.remain}</span>
      </div>
    </div>
  `).join("");
}

// ---------- 拼单 ----------
async function createGroup() {
  const groupId = document.getElementById("groupId").value;
  const d = await api("/api/group/create", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
      groupId,
      initiatorId: "U01",
      serviceArea: "A区",
      buildingId: "A1",
      members: [{
        userId: "U01",
        items: [{dishId: "D01", spec: "标准", qty: 2, price: 12}]
      }]
    })
  });
  if (d.ok) {
    summary("groupSummary", `甲创建成功，总额 ${d.totalAmount} 元`, true);
  } else {
    summary("groupSummary", d.msg, false);
  }
  show("groupOut", d);
}

async function addMember() {
  const groupId = document.getElementById("groupId").value;
  const d = await api(
    `/api/group/add-item?groupId=${groupId}&userId=U02&dishId=D02&spec=${encodeURIComponent("标准")}&qty=1&price=15&operatorId=U02`,
    {method: "POST"}
  );
  if (d.ok) {
    summary("groupSummary", `乙加入成功，总额 ${d.totalAmount} 元`, true);
  } else {
    summary("groupSummary", d.msg, false);
  }
  show("groupOut", d);
}

async function changeBuilding() {
  const groupId = document.getElementById("groupId").value;
  const buildingId = document.getElementById("newBuilding").value;
  const d = await api(
    `/api/group/building?groupId=${groupId}&buildingId=${buildingId}`,
    {method: "POST"}
  );
  if (d.ok) {
    summary("groupSummary", `已换到 ${buildingId} 栋，需要重新确认`, true);
  } else {
    summary("groupSummary", d.msg, false);
  }
  show("groupOut", d);
}

async function reconfirm() {
  const groupId = document.getElementById("groupId").value;
  const buildingId = document.getElementById("newBuilding").value;
  const d = await api(
    `/api/group/reconfirm?groupId=${groupId}&buildingId=${buildingId}`,
    {method: "POST"}
  );
  if (d.ok) {
    summary("groupSummary", `已重新确认 ${buildingId} 栋`, true);
  } else {
    summary("groupSummary", d.msg, false);
  }
  show("groupOut", d);
}

async function submitGroup() {
  const groupId = document.getElementById("groupId").value;
  const weekday = document.getElementById("weekdaySelect").value;
  const menuResp = await api("/api/menu/week/" + encodeURIComponent(weekday));
  if (!menuResp.ok) {
    summary("groupSummary", "请先选择有效星期", false);
    return;
  }
  const menuId = menuResp.menuId;
  const d = await api(
    `/api/group/submit?groupId=${groupId}&menuId=${encodeURIComponent(menuId)}&operatorId=U01`,
    {method: "POST"}
  );
  if (d.ok) {
    summary("groupSummary", "提交成功，供应量已扣减", true);
    await loadWeekMenu();
  } else {
    summary("groupSummary", d.msg, false);
  }
  show("groupOut", d);
}

async function exitMember() {
  const groupId = document.getElementById("groupId").value;
  const d = await api(
    `/api/group/exit?groupId=${groupId}&userId=U02`,
    {method: "POST"}
  );
  if (d.ok) {
    summary("groupSummary", `乙退出，剩余应付 ${d.totalAmount} 元`, true);
  } else {
    summary("groupSummary", d.msg, false);
  }
  show("groupOut", d);
}

async function transfer() {
  const groupId = document.getElementById("groupId").value;
  const d = await api(
    `/api/group/transfer?groupId=${groupId}&newInitiator=U03`,
    {method: "POST"}
  );
  if (d.ok) {
    summary("groupSummary", `发起权已转交给 ${d.initiatorId}`, true);
  } else {
    summary("groupSummary", d.msg, false);
  }
  show("groupOut", d);
}

// ---------- 档口 ----------
async function stopDish() {
  const stallId = document.getElementById("stallId").value;
  const dishId = document.getElementById("dishId").value;
  const d = await api(
    `/api/dish/stop?stallId=${stallId}&dishId=${dishId}`,
    {method: "POST"}
  );
  if (d.ok) {
    summary("stopSummary", `停售完成，影响 ${d.affected.length} 笔订单`, true);
    await loadWeekMenu();
  } else {
    summary("stopSummary", d.msg, false);
  }
  show("stopOut", d);
}

async function createDemoOrder() {
  const orderId = document.getElementById("statusOrderId").value;
  const items = [];

  const d1 = await api("/api/ids/item");
  items.push({
    itemId: d1.id,
    dishId: "D01",
    spec: "标准",
    qty: 1,
    price: 12,
    ownerId: "U01",
    status: "making",
    refundAmount: 0
  });

  const d2 = await api("/api/ids/item");
  items.push({
    itemId: d2.id,
    dishId: "D02",
    spec: "标准",
    qty: 1,
    price: 15,
    ownerId: "U02",
    status: "paid",
    refundAmount: 0
  });

  const d3 = await api("/api/ids/item");
  items.push({
    itemId: d3.id,
    dishId: "D01",
    spec: "加饭",
    qty: 1,
    price: 12,
    ownerId: "U03",
    status: "ready",
    refundAmount: 0
  });

  const r = await api("/api/order/create", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
      orderId,
      payerId: "U01",
      stallId: "S01",
      supplyDate: "2027-01-10",
      timeSlot: "11:30-12:30",
      serviceArea: "A区",
      buildingId: "A1",
      promisedTime: "12:20",
      items
    })
  });

  renderItems(items);
  summary("pickupSummary", `已创建订单 ${orderId}，共 ${items.length} 条明细`, true);
  show("statusOut", r);
}

function renderItems(items) {
  const box = document.getElementById("itemList");
  const select = document.getElementById("statusItemId");
  box.innerHTML = items.map(it => `
    <div class="menu-item">
      <div>
        <strong>${it.itemId}</strong>
        <span class="sub">${it.dishId} · ${it.spec} · ￥${it.price}</span>
      </div>
      <div class="menu-right">
        <span>${statusText(it.status)}</span>
      </div>
    </div>
  `).join("");

  select.innerHTML = items.map(it => {
    const opt = document.createElement("option");
    opt.value = it.itemId;
    opt.textContent = `${it.itemId}（${statusText(it.status)}）`;
    return opt.outerHTML;
  }).join("");
}

function statusText(s) {
  const map = {
    making: "制作中",
    ready: "已出餐",
    paid: "已付款",
    cancelled: "已取消",
    handed_over: "已交接",
    delivered: "已送达"
  };
  return map[s] || s;
}

async function setItemStatus() {
  const orderId = document.getElementById("statusOrderId").value;
  const itemId = document.getElementById("statusItemId").value;
  const status = document.getElementById("statusValue").value;
  const d = await api(
    `/api/order/item-status?orderId=${orderId}&itemId=${itemId}&status=${status}`,
    {method: "POST"}
  );
  if (d.ok) {
    summary("pickupSummary", `明细 ${d.itemId} 已改为${statusText(d.status)}`, true);
  } else {
    summary("pickupSummary", d.msg, false);
  }
  show("statusOut", d);
}

async function canPickup() {
  const orderId = document.getElementById("statusOrderId").value;
  const d = await api(`/api/order/${orderId}/pickup`);
  if (d.ok) {
    summary("pickupSummary", "整单已出餐，可以取餐", true);
  } else {
    summary("pickupSummary", `${d.msg}（${d.item || ""}）`, false);
  }
  show("statusOut", d);
}

// ---------- 配送 ----------
async function showCourierBuildings(courierId) {
  const d = await api(`/api/courier/${courierId}/buildings`);
  if (d.ok) {
    summary(
      "courierBuildingsSummary",
      `${courierId} 负责楼栋：${d.buildings.join("、")}`,
      true
    );
  } else {
    summary("courierBuildingsSummary", "查询失败", false);
  }
}

async function createTask() {
  const taskId = document.getElementById("taskIdCreate").value;
  const orderId = document.getElementById("taskOrderId").value;
  const buildingId = document.getElementById("taskBuildingId").value;
  const d = await api("/api/task/create", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({taskId, orderId, buildingId})
  });
  document.getElementById("taskId").value = taskId;
  document.getElementById("reassignTaskId").value = taskId;
  if (d.ok) {
    summary("taskCreateSummary", `任务 ${d.taskId} 已创建`, true);
  } else {
    summary("taskCreateSummary", d.msg, false);
  }
  show("taskCreateOut", d);
}

async function claimTask() {
  const taskId = document.getElementById("taskId").value;
  const courierId = document.getElementById("courierId").value;
  const d = await api(
    `/api/task/claim?taskId=${taskId}&courierId=${courierId}`,
    {method: "POST"}
  );
  if (d.ok) {
    summary("taskSummary", `${d.courierId} 申领成功`, true);
  } else {
    summary("taskSummary", d.msg, false);
  }
  show("taskOut", d);
}

async function loadCourierTasks() {
  const courierId = document.getElementById("viewCourierId").value;
  const d = await api(`/api/tasks/by-courier/${courierId}`);
  const box = document.getElementById("courierTaskList");

  if (!d.ok || !d.tasks || !d.tasks.length) {
    box.innerHTML = "";
    summary("viewTaskSummary", "该配送员暂无任务", false);
    show("viewTaskOut", d);
    return;
  }

  box.innerHTML = d.tasks.map(t => `
    <div class="menu-item" onclick="getTask('${t.taskId}')" style="cursor:pointer">
      <div>
        <strong>${t.taskId}</strong>
        <span class="sub">订单 ${t.orderId} · 楼栋 ${t.buildingId} · ${t.status}</span>
      </div>
      <div class="menu-right"><span>点击查看</span></div>
    </div>
  `).join("");

  summary(
    "viewTaskSummary",
    `${courierId} 共有 ${d.tasks.length} 个任务，点击任务查看详情`,
    true
  );
  show("viewTaskOut", d);
}

async function getTask(taskId) {
  const courierId = document.getElementById("viewCourierId").value;
  const d = await api(`/api/task/${taskId}?courierId=${courierId}`);
  if (d.ok) {
    summary("viewTaskSummary", `任务 ${d.taskId} 当前由 ${d.courierId} 负责`, true);
  } else {
    summary("viewTaskSummary", d.msg, false);
  }
  show("viewTaskOut", d);
}

async function reassignTask() {
  const taskId = document.getElementById("reassignTaskId").value;
  const newCourier = document.getElementById("newCourier").value;
  const buildingId = document.getElementById("reassignBuilding").value;
  const d = await api(
    `/api/task/reassign?taskId=${taskId}&newCourier=${newCourier}&buildingId=${buildingId}`,
    {method: "POST"}
  );
  if (d.ok) {
    summary("reassignSummary", `已改派给 ${d.courierId}`, true);
  } else {
    summary("reassignSummary", d.msg, false);
  }
  show("reassignOut", d);
}

function fillNow() {
  const d = new Date();
  const hh = String(d.getHours()).padStart(2, "0");
  const mm = String(d.getMinutes()).padStart(2, "0");
  document.getElementById("arrivedAt").value = `${hh}:${mm}`;
  document.getElementById("handoverAt").value = `${hh}:${mm}`;
}

async function confirmDelivery() {
  const orderId = document.getElementById("deliverOrderId").value;
  const arrivedAt = document.getElementById("arrivedAt").value;
  const handoverAt = document.getElementById("handoverAt").value;
  const courierId = document.getElementById("deliverCourierId").value;
  const d = await api(
    `/api/order/delivery?orderId=${orderId}&arrivedAt=${arrivedAt}&handoverAt=${handoverAt}&courierId=${courierId}`,
    {method: "POST"}
  );
  if (d.ok) {
    summary(
      "deliverSummary",
      d.onTime ? "已送达，按时送达" : "已送达，已超时",
      d.onTime
    );
  } else {
    summary("deliverSummary", d.msg, false);
  }
  show("deliverOut", d);
}

async function loadStats() {
  const area = document.getElementById("statArea").value;
  const slot = document.getElementById("statSlot").value;
  const [slotStart, slotEnd] = slot.split("-");
  const d = await api(
    `/api/stats/on-time?serviceArea=${encodeURIComponent(area)}&slotStart=${encodeURIComponent(slotStart)}&slotEnd=${encodeURIComponent(slotEnd)}`
  );
  if (d.ok) {
    const rate = Math.round(d.rate * 100);
    summary(
      "statsSummary",
      `${area} ${slot}：共 ${d.total} 单，准时 ${d.onTime} 单，准时率 ${rate}%`,
      true
    );
  } else {
    summary("statsSummary", d.msg, false);
  }
  show("statsOut", d);
}

window.addEventListener("load", async () => {
  applyRole("student");

  await newGroupId();
  await newOrderId();
  await newTaskId();
  await newTaskOrderId();
  fillNow();

  const weekday = "周一";
  const first = await api("/api/menu/week/" + encodeURIComponent(weekday));
  if (!first.ok) {
    await api("/api/menu/build-week", {method: "POST"});
  }
  await loadWeekMenu();

  document.getElementById("weekdaySelect").addEventListener("change", loadWeekMenu);

  ["groupOut", "statsOut", "stopOut", "statusOut", "taskCreateOut", "taskOut",
   "viewTaskOut", "reassignOut", "deliverOut"].forEach(id => {
    document.getElementById(id).textContent = "";
  });

  ["groupSummary", "statsSummary", "stopSummary", "pickupSummary",
   "taskCreateSummary", "taskSummary", "viewTaskSummary", "reassignSummary",
   "deliverSummary"].forEach(id => {
    document.getElementById(id).textContent = "当前没有操作";
  });

  document.getElementById("courierBuildingsSummary").textContent = "点击按钮查看";
});
