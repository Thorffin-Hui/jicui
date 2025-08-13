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

  const jsonData = {
    state: "rejected", // 設備狀態為批准
  };

  const formData = new FormData();

  // 將所有文字作為一個 JSON 字串附加
  // 後端將可以透過 'metadata' 這個鍵來獲取這個字串
  formData.append("metadata", JSON.stringify(jsonData));

  // 发送 JSON 请求
  fetch(url, {
    method: "POST",
    body: formData,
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
  console.log("1. approveDevice 函式已啟動。");
  const deviceId = getDeviceIdFromURL(); // 假設這個函式能正常運作
  const url = `/admin_form/${deviceId}`;

  // 獲取檔案輸入框和其中的檔案
  const fileInput = document.querySelector(
    'input[name="certificate-attachment"]'
  );
  console.log(fileInput);

  const file = fileInput.files.length > 0 ? fileInput.files[0] : null;

  console.log(file);

  const jsonData = {
    state: "approved", // 設備狀態為批准
    strongCheck: document.querySelector('input[name="strong-check"]').checked,
    authorization: document.querySelector('input[name="authorization"]')
      .checked,
    certificateNumber: document.querySelector(
      'input[name="certificate-number"]'
    ).value,
    traceabilityAgency: document.querySelector(
      'input[name="traceability-agency"]'
    ).value,
    traceabilityDate: document.querySelector('input[name="traceability-date"]')
      .value,
    traceabilityExpiry: document.querySelector(
      'input[name="traceability-expiry"]'
    ).value,
    certificateNature: document.querySelector(
      'input[name="certificate-nature"]:checked'
    )?.value,
    technicalStandard: document.querySelector(
      'input[name="technical-standard"]'
    ).value,
  };

  console.log(jsonData);
  // --- 3. 建立 FormData 並附加資料 ---
  const formData = new FormData();

  // 將所有文字/布林資料作為一個 JSON 字串附加
  // 後端將可以透過 'metadata' 這個鍵來獲取這個字串
  formData.append("metadata", JSON.stringify(jsonData));

  // 发送 JSON 请求

  // 如果使用者選擇了檔案，就附加檔案
  // 後端將可以透過 'certificate' 這個鍵來獲取檔案
  if (file) {
    formData.append("certificate", file);
  }

  // --- 4. 發送 FormData 請求 ---
  fetch(url, {
    method: "POST",
    // 當 body 是 FormData 時，不要手動設定 'Content-Type'。
    // 瀏覽器會自動設為 'multipart/form-data' 並加上必要的 boundary。
    body: formData,
  })
    .then((response) => {
      if (response.ok) {
        console.log("设备状态已更新，文件已上传");
        window.location.href = "/user_submit_list"; // 跳转到用户提交列表
      } else {
        // 如果伺服器回傳錯誤，嘗試解析錯誤訊息
        return response.json().then((errorData) => {
          console.error("更新失败:", errorData);
          // 可以在此處向使用者顯示錯誤訊息
        });
      }
    })
    .catch((error) => {
      console.error("发生网络错误或请求设置错误:", error);
    });
}
