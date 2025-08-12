"use strict";
// 从当前 URL 提取设备 ID
function getDeviceIdFromURL() {
  const path = window.location.pathname; // 获取当前 URL 路径
  const deviceId = path.split("/").pop();
  console.log(deviceId);
  // 获取路径中的最后一个部分（设备ID）
  return deviceId;
}

function rejectDevice() {
  const deviceId = getDeviceIdFromURL(); // 获取设备ID
  const url = `/admin_form/${deviceId}`; // 使用设备ID构建 URL

  // 发送 JSON 请求
  fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      state: "rejected", // 设备状态为 驳回
    }),
  })
    .then((response) => {
      if (response.ok) {
        console.log("设备状态已更新");
        window.location.href = "/user_submit_list"; // 跳转到用户提交列表
      } else {
        return response.json().then((errorData) => {
          console.error("更新失败:", errorData);
        });
      }
    })
    .catch((error) => {
      console.error("发生错误:", error);
    });
}

function approveDevice() {
  const deviceId = getDeviceIdFromURL(); // 获取设备ID
  const url = `/admin_form/${deviceId}`; // 使用设备ID构建 URL

  // 发送 JSON 请求
  fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      state: "approved", // 设备状态为 驳回
      strongCheck: document.querySelector('input[name="strong-check"]').checked, // 获取复选框状态
      authorization: document.querySelector('input[name="authorization"]')
        .checked, // 获取复选框状态
      certificateNumber: document.querySelector(
        'input[name="certificate-number"]'
      ).value,
      traceabilityAgency: document.querySelector(
        'input[name="traceability-agency"]'
      ).value,
      traceabilityDate: document.querySelector(
        'input[name="traceability-date"]'
      ).value,
      traceabilityExpiry: document.querySelector(
        'input[name="traceability-expiry"]'
      ).value,
      certificateNature: document.querySelector(
        'input[name="certificate-nature"]:checked'
      )?.value,
      technicalStandard: document.querySelector(
        'input[name="technical-standard"]'
      ).value,
    }),
  })
    .then((response) => {
      if (response.ok) {
        console.log("设备状态已更新");
        window.location.href = "/user_submit_list"; // 跳转到用户提交列表
      } else {
        return response.json().then((errorData) => {
          console.error("更新失败:", errorData);
        });
      }
    })
    .catch((error) => {
      console.error("发生错误:", error);
    });
}
