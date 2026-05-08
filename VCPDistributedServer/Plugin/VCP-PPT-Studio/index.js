const fs = require('fs').promises;
const path = require('path');
const { exec } = require('child_process');
const { promisify } = require('util');

const execAsync = promisify(exec);

/**
 * VCP 插件标准入口：读取 stdin -> 执行 -> 打印 stdout
 */
async function main() {
  try {
    // 1. 读取标准输入
    const input = await readStdin();
    
    // 2. 解析 JSON 参数
    const args = JSON.parse(input);
    
    // 3. 路由分发
    const command = args.command;
    if (!command) {
      throw new Error("缺少 'command' 字段");
    }

    let result;
    if (command === 'InitProject') {
      result = await handleInitProject(args);
    } else if (command === 'SaveSVG') {
      result = await handleSaveSVG(args);
    } else if (command === 'Compile') {
      result = await handleCompile(args);
    } else {
      throw new Error(`未知的命令: ${command}`);
    }

    // 4. 打印成功结果到 stdout
    console.log(JSON.stringify({
      status: 'success',
      result: result
    }));

  } catch (error) {
    // 5. 打印错误结果到 stdout
    console.log(JSON.stringify({
      status: 'error',
      error: error.message
    }));
    process.exit(1);
  }
}

/**
 * 读取 stdin 的辅助函数
 */
function readStdin() {
  return new Promise((resolve) => {
    let data = '';
    process.stdin.setEncoding('utf8');
    process.stdin.on('data', (chunk) => data += chunk);
    process.stdin.on('end', () => resolve(data));
  });
}

/**
 * 处理 InitProject 命令
 */
async function handleInitProject(args) {
  const { projectName, pptMasterPath: inputPath } = args;
  
  // 获取配置：优先传入参数，其次环境变量(由 config.env 注入)，最后硬编码默认值
  const basePath = inputPath || process.env.PPT_MASTER_PATH || "E:\\vcp\\ppt-master";

  if (!projectName) {
    throw new Error("projectName 不能为空");
  }

  const projectRoot = path.join(basePath, 'projects', projectName);
  const subDirs = ['svg_output', 'notes', 'outputs'];

  // 检查并创建目录
  try {
    await fs.access(projectRoot);
  } catch (e) {
    await fs.mkdir(projectRoot, { recursive: true });
  }

  for (const dir of subDirs) {
    await fs.mkdir(path.join(projectRoot, dir), { recursive: true });
  }

  return {
    message: `项目 "${projectName}" 初始化成功`,
    projectPath: projectRoot
  };
}

/**
 * 处理 SaveSVG 命令
 */
async function handleSaveSVG(args) {
  const { projectPath, fileName, content } = args;

  if (!projectPath) {
    throw new Error("projectPath 不能为空");
  }
  if (!fileName) {
    throw new Error("fileName 不能为空");
  }
  if(!content) {
    throw new Error("content 不能为空");
  }

  // 构建目标文件路径: {projectPath}/svg_output/{fileName}
  const targetDir = path.join(projectPath, 'svg_output');
  const targetFile = path.join(targetDir, fileName);

  // 确保目录存在
  await fs.mkdir(targetDir, { recursive: true });

  // 写入文件
  await fs.writeFile(targetFile, content, 'utf8');

  return {
    message: `文件 "${fileName}" 保存成功`,
    filePath: targetFile
  };
}

/**
 * 处理 Compile 命令
 */
async function handleCompile(args) {
  const { projectPath, pythonExe } = args;
  const pythonCmd = pythonExe || 'python';

  if (!projectPath) {
    throw new Error("projectPath 不能为空");
  }

  // 1. 检查项目目录是否存在
  try {
    await fs.access(projectPath);
  } catch (e) {
    throw new Error(`项目目录不存在: ${projectPath}`);
  }

  // 2. 构造 Python 脚本路径
  // projectPath 结构: {Root}/projects/{ProjectName}
  // 所以 Root = path.dirname(path.dirname(projectPath))
  const pptMasterRoot = path.dirname(path.dirname(projectPath));
  const scriptPath = path.join(pptMasterRoot, 'skills', 'ppt-master', 'scripts', 'svg_to_pptx.py');

  // 检查脚本是否存在
  try {
    await fs.access(scriptPath);
  } catch (e) {
    throw new Error(`Python 脚本未找到: ${scriptPath}`);
  }

  // 3. 构造命令
  // 命令格式: python {scriptPath} {projectPath} -s final
  const command = `"${pythonCmd}" "${scriptPath}" "${projectPath}" -s final`;

  try {
    // 4. 执行命令
    const { stdout, stderr } = await execAsync(command, { 
      cwd: projectPath, 
      timeout: 60000,
      windowsHide: true 
    });

    // 5. 检查输出文件
    const outputFile = path.join(projectPath, 'outputs', 'presentation.pptx');
    try {
      await fs.access(outputFile);
      const stats = await fs.stat(outputFile);
      
      return {
        message: "PPTX 编译成功",
        outputPath: outputFile,
        size: stats.size,
        log: stdout
      };
    } catch (e) {
      throw new Error("编译完成但未找到输出文件 presentation.pptx");
    }

  } catch (error) {
    let errorMsg = error.message;
    if (error.killed && error.signal === 'SIGTERM') {
      errorMsg = "编译超时 (超过60秒)";
    }
    throw new Error(`Python 执行失败: ${errorMsg}`);
  }
}

// 启动
main();