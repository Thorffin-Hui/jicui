document.addEventListener("DOMContentLoaded", () => {
  // 获取自动填充按钮
  const autoFillButton = document.querySelector(".auto-fill");

  autoFillButton.addEventListener("click", async () => {
    event.preventDefault();
    // 获取管理编号输入框的值
    const managementNumberInput = document.querySelector(
      'input[name="management_number"]'
    );
    const managementNumber = managementNumberInput.value;

    if (!managementNumber) {
      alert("请输入管理编号！");
      return;
    }

    try {
      // 异步获取 JSON 数据
      const response = await fetch("static/data/auto-fill.json");
      const data = await response.json();
      console.log(data);

      // 查找匹配的设备信息
      const deviceData = data.find(
        (device) => device.management_number === managementNumber
      );

      if (deviceData) {
        // 找到数据，开始填充
        document.querySelector('input[name="device_name"]').value =
          deviceData.device_name;
        document.querySelector('input[name="device_type"]').value =
          deviceData.device_type;
        document.querySelector('input[name="manufacturing_number"]').value =
          deviceData.manufacturing_number;
        document.querySelector('input[name="department"]').value =
          deviceData.department;
        document.querySelector('input[name="remark"]').value =
          deviceData.remark;
      } else {
        alert("未找到对应的设备信息！");
      }
    } catch (error) {
      console.error("获取或解析JSON文件时出错:", error);
      alert("自动填充失败，请检查数据源。");
    }
  });
});
