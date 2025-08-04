// 测试问题聚合逻辑

// 模拟计算文本相似度的函数
const calculateSimilarity = (str1, str2) => {
  // 移除数字、标点符号，只保留核心文字内容
  const normalize = (str) => {
    return str
      .replace(/\d+/g, '') // 移除数字
      .replace(/[，。、；：！？()（）\[\]【】""'']/g, '') // 移除标点
      .replace(/\s+/g, '') // 移除空格
      .toLowerCase();
  };
  
  const norm1 = normalize(str1);
  const norm2 = normalize(str2);
  
  if (norm1 === norm2) return 1;
  if (norm1.length === 0 || norm2.length === 0) return 0;
  
  // 计算最长公共子序列长度
  const lcs = (a, b) => {
    const dp = Array(a.length + 1).fill().map(() => Array(b.length + 1).fill(0));
    for (let i = 1; i <= a.length; i++) {
      for (let j = 1; j <= b.length; j++) {
        if (a[i-1] === b[j-1]) {
          dp[i][j] = dp[i-1][j-1] + 1;
        } else {
          dp[i][j] = Math.max(dp[i-1][j], dp[i][j-1]);
        }
      }
    }
    return dp[a.length][b.length];
  };
  
  const lcsLength = lcs(norm1, norm2);
  const maxLength = Math.max(norm1.length, norm2.length);
  return lcsLength / maxLength;
};

// 测试用例
const testCases = [
  {
    description: "相同问题但发票号不同",
    issues: [
      {
        rule_name: "连号",
        detail: "发票号码 12345 与上一张发票 12344 连号",
        severity: "warn",
        invoice_id: 1
      },
      {
        rule_name: "连号", 
        detail: "发票号码 12347 与上一张发票 12346 连号",
        severity: "warn",
        invoice_id: 2
      }
    ],
    expectedGroups: 1
  },
  {
    description: "相似金额异常问题",
    issues: [
      {
        rule_name: "金额异常",
        detail: "发票金额 5000.00 超过平均值3倍(阈值: 1500.00)",
        severity: "error",
        invoice_id: 3
      },
      {
        rule_name: "金额异常",
        detail: "发票金额 6000.00 超过平均值3倍(阈值: 1500.00)", 
        severity: "error",
        invoice_id: 4
      }
    ],
    expectedGroups: 1
  },
  {
    description: "不同规则的问题",
    issues: [
      {
        rule_name: "连号",
        detail: "发票号码连续",
        severity: "warn",
        invoice_id: 5
      },
      {
        rule_name: "金额异常",
        detail: "金额过高",
        severity: "error",
        invoice_id: 6
      }
    ],
    expectedGroups: 2
  }
];

// 运行测试
console.log("开始测试问题聚合逻辑...");

testCases.forEach((testCase, index) => {
  console.log(`\n测试用例 ${index + 1}: ${testCase.description}`);
  
  // 模拟分组逻辑
  const groups = {};
  const SIMILARITY_THRESHOLD = 0.7;
  
  testCase.issues.forEach(issue => {
    let groupKey = null;
    let cleanDetail = issue.detail
      .replace(/发票号码\s*[\w\d-]+/g, '发票号码')
      .replace(/金额\s*[\d.,]+/g, '金额')
      .replace(/¥[\d.,]+/g, '金额')
      .replace(/阈值:\s*[\d.,]+/g, '阈值')
      .trim();
    
    // 查找相似分组
    for (const existingKey of Object.keys(groups)) {
      const existingGroup = groups[existingKey];
      
      if (existingGroup.rule_name !== issue.rule_name) continue;
      
      const similarity = calculateSimilarity(cleanDetail, existingGroup.cleanDetail);
      
      if (similarity >= SIMILARITY_THRESHOLD) {
        groupKey = existingKey;
        break;
      }
    }
    
    if (!groupKey) {
      groupKey = `${issue.rule_name}|${Date.now()}|${Math.random()}`;
      groups[groupKey] = {
        rule_name: issue.rule_name,
        severity: issue.severity,
        detail: cleanDetail,
        cleanDetail: cleanDetail,
        invoices: []
      };
    }
    
    groups[groupKey].invoices.push({
      invoice_id: issue.invoice_id,
      original_detail: issue.detail
    });
  });
  
  const actualGroups = Object.keys(groups).length;
  const passed = actualGroups === testCase.expectedGroups;
  
  console.log(`  期望分组数: ${testCase.expectedGroups}`);
  console.log(`  实际分组数: ${actualGroups}`);
  console.log(`  测试结果: ${passed ? '✅ 通过' : '❌ 失败'}`);
  
  if (!passed) {
    console.log(`  分组详情:`, groups);
  }
});

console.log("\n测试完成!");