"user strict";

// 获取表单数据并创建 JSON 请求体
function getFormData() {
  const isAuthorizeCheck = document.querySelector(
    'input[name="authorize-check"]:checked'
  );
  const isCalibrationFactor = document.querySelector(
    'input[name="calibration-factor"]:checked'
  );
  const measurementConfirmBasis = document.querySelector(
    'input[name="measurement-confirm-basis"]'
  );
  const confirmConclusion = document.querySelector(
    'input[name="confirm-conclusion"]:checked'
  );

  if (
    !isAuthorizeCheck ||
    !isCalibrationFactor ||
    !measurementConfirmBasis ||
    !confirmConclusion
  ) {
    console.error("某些表单元素未正确选择");
    return;
  }

  return {
    is_authorize_check: isAuthorizeCheck.value === "True", // 将 "True" 或 "False" 转换为布尔值
    is_calibration_factor: isCalibrationFactor.value === "need-update", // "need-update" 转为布尔值
    measurement_confirm_basis: measurementConfirmBasis.value,
    confirm_conclusion: confirmConclusion.value,
  };
}
// 提交表单数据
function submitForm(state) {
  const deviceId = window.location.pathname.split("/").pop(); // 从 URL 中获取设备 ID
  const url = `/admin_form_followed/${deviceId}`;

  let data = {};

  if (state == "approved") {
    data = getFormData(); // 获取表单数据
  }

  data.state = state; // 加上状态字段（驳回或批准）

  // 发送 JSON 请求
  fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(data), // 将数据转为 JSON 格式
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
