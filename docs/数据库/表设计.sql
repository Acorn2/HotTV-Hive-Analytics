
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ----------------------------
-- Table structure for tv
-- ----------------------------
DROP TABLE IF EXISTS `tv`;
CREATE TABLE `tv`  (
  `id` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT 'id',
  `media_id` bigint(0) NULL DEFAULT NULL COMMENT 'b站id',
  `title` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '电视剧名称',
  `actor` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '演员',
  `tags` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '标签',
  `orders` bigint(0) NOT NULL COMMENT 'order 当日查询的排行',
  `created` timestamp(0) NOT NULL DEFAULT CURRENT_TIMESTAMP(0) ON UPDATE CURRENT_TIMESTAMP(0) COMMENT '插入时间',
  `updated` timestamp(0) NULL DEFAULT NULL COMMENT '更新时间',
  `number` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '播放数量',
  `rate_count` int(0) NULL DEFAULT 0 COMMENT '点评人数',
  `rate_source` double NULL DEFAULT NULL COMMENT '分数',
  PRIMARY KEY (`id`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci COMMENT = '电视剧' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Table structure for tv_actor
-- ----------------------------
DROP TABLE IF EXISTS `tv_actor`;
CREATE TABLE `tv_actor`  (
  `id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT 'id',
  `actor` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '演员名',
  `number` bigint(0) NULL DEFAULT NULL COMMENT '数量',
  `created` timestamp(0) NOT NULL DEFAULT CURRENT_TIMESTAMP(0) ON UPDATE CURRENT_TIMESTAMP(0) COMMENT '插入时间',
  `updated` timestamp(0) NULL DEFAULT NULL COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci COMMENT = '演员' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Table structure for tv_areas
-- ----------------------------
DROP TABLE IF EXISTS `tv_areas`;
CREATE TABLE `tv_areas`  (
  `id` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT 'id',
  `area_id` bigint(0) NULL DEFAULT NULL COMMENT '地区 id',
  `area` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '地区',
  `number` bigint(0) NULL DEFAULT NULL COMMENT '数量',
  `created` timestamp(0) NOT NULL DEFAULT CURRENT_TIMESTAMP(0) ON UPDATE CURRENT_TIMESTAMP(0) COMMENT '插入时间',
  `updated` timestamp(0) NULL DEFAULT NULL COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci COMMENT = '地区' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Records of tv_areas
-- ----------------------------
INSERT INTO `tv_areas` VALUES ('1', 1, '中国大陆', 67, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_areas` VALUES ('14', 14, '俄罗斯', 1, '2024-11-20 19:41:23', '2024-11-20 19:41:24');
INSERT INTO `tv_areas` VALUES ('2', 2, '日本', 47, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_areas` VALUES ('3', 3, '美国', 18, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_areas` VALUES ('35', 35, '意大利', 1, '2024-11-20 19:40:44', '2024-11-20 19:40:44');
INSERT INTO `tv_areas` VALUES ('4', 4, '英国', 8, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_areas` VALUES ('7', 7, '中国台湾', 4, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_areas` VALUES ('8', 8, '韩国', 9, '2024-11-20 19:42:03', '2024-11-20 19:42:03');

-- ----------------------------
-- Table structure for tv_tags
-- ----------------------------
DROP TABLE IF EXISTS `tv_tags`;
CREATE TABLE `tv_tags`  (
  `id` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT 'id',
  `tag_id` bigint(0) NULL DEFAULT NULL COMMENT 'b 站标签名',
  `tag_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '标签名',
  `tag_number` bigint(0) NULL DEFAULT NULL COMMENT '数量',
  `created` timestamp(0) NOT NULL DEFAULT CURRENT_TIMESTAMP(0) ON UPDATE CURRENT_TIMESTAMP(0) COMMENT '插入时间',
  `updated` timestamp(0) NULL DEFAULT NULL COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci COMMENT = '标签' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Records of tv_tags
-- ----------------------------
INSERT INTO `tv_tags` VALUES ('10017', 10017, '穿越', 5, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10018', 10018, '奇幻', 32, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10021', 10021, '搞笑', 46, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10023', 10023, '科幻', 3, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10033', 10033, '历史', 7, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10039', 10039, '励志', 7, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10050', 10050, '剧情', 110, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10057', 10057, '悬疑', 31, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10058', 10058, '战争', 6, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10061', 10061, '家庭', 10, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10078', 10078, '武侠', 4, '2024-11-20 19:41:23', '2024-11-20 19:41:24');
INSERT INTO `tv_tags` VALUES ('10079', 10079, '青春', 11, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10080', 10080, '都市', 33, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10081', 10081, '古装', 13, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10083', 10083, '经典', 5, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10084', 10084, '情感', 45, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10087', 10087, '农村', 1, '2024-11-20 19:40:44', '2024-11-20 19:40:44');
INSERT INTO `tv_tags` VALUES ('10088', 10088, '刑侦', 3, '2024-11-20 19:42:03', '2024-11-20 19:42:03');
INSERT INTO `tv_tags` VALUES ('10103', 10103, '短剧', 16, '2024-11-20 19:42:03', '2024-11-20 19:42:03');

-- ----------------------------
-- Table structure for user
-- ----------------------------
DROP TABLE IF EXISTS `user`;
CREATE TABLE `user`  (
  `id` int(0) NOT NULL AUTO_INCREMENT COMMENT 'id',
  `username` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '用户名',
  `password` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '密码',
  PRIMARY KEY (`id`) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 1 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci COMMENT = '用户' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Records of user
-- ----------------------------
INSERT INTO `user` VALUES (1, '1', '1');

SET FOREIGN_KEY_CHECKS = 1;
