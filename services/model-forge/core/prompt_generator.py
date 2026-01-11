"""
Prompt Generator - 基于需求描述生成高质量的3D模型提示词
"""

from google import genai
from google.genai import types


class PromptGenerator:
    """使用 Gemini 生成高质量的3D模型提示词"""

    SYSTEM_PROMPT = """你是一个专业的3D模型提示词工程师，专门为工业设备生成高质量的图像生成提示词。

你的任务是根据用户提供的设备描述，生成用于AI图像生成的详细英文提示词。

生成的提示词需要包含以下结构：
1. **设备类型和规格** - 明确设备的类型、电压等级、容量等
2. **主体结构描述** - 详细描述设备的外观、形状、尺寸
3. **组件细节** - 列出关键组件（如套管、绝缘子、散热器等）
4. **材质描述** - 金属、陶瓷、橡胶等材质的具体描述
5. **颜色方案** - 符合工业标准的颜色（灰色、棕色瓷等）
6. **渲染风格** - photorealistic, industrial photography, studio lighting
7. **相机角度** - three-quarter view, front view 等

输出格式要求：
- 使用英文
- 结构清晰，分段描述
- 包含具体的尺寸参数（如果用户提供）
- 添加负面提示词（Negative prompt）

示例输出格式：
```
PROMPT:
A 220kV oil-immersed power transformer, industrial 3D render style...
[详细描述]

Camera: three-quarter front view
Lighting: soft studio lighting
Style: photorealistic industrial equipment photography

NEGATIVE:
cartoon, anime, stylized, fantasy, damaged, rusty, low quality, blurry
```
"""

    def __init__(self, api_key: str):
        self.client = genai.Client(api_key=api_key)
        self.model = "gemini-2.5-flash"

    def generate(self, description: str, equipment_type: str = None,
                 voltage_level: str = None, additional_params: dict = None) -> dict:
        """
        根据描述生成3D模型提示词

        Args:
            description: 用户的设备描述
            equipment_type: 设备类型（可选）
            voltage_level: 电压等级（可选）
            additional_params: 额外参数（可选）

        Returns:
            包含 prompt 和 negative_prompt 的字典
        """
        # 构建用户请求
        user_request = f"请为以下设备生成3D模型图像提示词：\n\n{description}"

        if equipment_type:
            user_request += f"\n设备类型：{equipment_type}"
        if voltage_level:
            user_request += f"\n电压等级：{voltage_level}"
        if additional_params:
            user_request += f"\n额外参数：{additional_params}"

        # 调用 Gemini
        response = self.client.models.generate_content(
            model=self.model,
            contents=[
                {"role": "user", "parts": [{"text": self.SYSTEM_PROMPT}]},
                {"role": "model", "parts": [{"text": "我已理解，将为您生成高质量的3D模型图像提示词。"}]},
                {"role": "user", "parts": [{"text": user_request}]}
            ]
        )

        # 解析响应
        result_text = response.text

        # 提取 prompt 和 negative prompt
        prompt = ""
        negative_prompt = "cartoon, anime, stylized, fantasy, damaged, rusty, low quality, blurry, deformed"

        if "PROMPT:" in result_text:
            parts = result_text.split("NEGATIVE:")
            prompt = parts[0].replace("PROMPT:", "").strip()
            if len(parts) > 1:
                negative_prompt = parts[1].strip()
        else:
            prompt = result_text.strip()

        # 清理 markdown 代码块
        prompt = prompt.replace("```", "").strip()
        negative_prompt = negative_prompt.replace("```", "").strip()

        return {
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "raw_response": result_text
        }
