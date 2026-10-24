module s298_bench (G0,
    G1,
    G66,
    G67,
    G117,
    G118,
    G2,
    G132,
    G133,
    blif_clk_net,
    blif_reset_net);
 input G0;
 input G1;
 output G66;
 output G67;
 output G117;
 output G118;
 input G2;
 output G132;
 output G133;
 input blif_clk_net;
 input blif_reset_net;

 wire G10;
 wire G11;
 wire G12;
 wire G13;
 wire G14;
 wire G15;
 wire G16;
 wire G17;
 wire G18;
 wire G19;
 wire G20;
 wire G21;
 wire G22;
 wire G23;
 wire _087_;
 wire _088_;
 wire _090_;
 wire _091_;
 wire _093_;
 wire _106_;
 wire _107_;
 wire _108_;
 wire _109_;
 wire _110_;
 wire _111_;
 wire _112_;
 wire _113_;
 wire _114_;
 wire _119_;
 wire _120_;
 wire _121_;
 wire _122_;
 wire _123_;
 wire _124_;
 wire _125_;
 wire _126_;
 wire _127_;
 wire _128_;
 wire _129_;
 wire _130_;
 wire _131_;
 wire _132_;
 wire _134_;
 wire _135_;
 wire _136_;
 wire _137_;
 wire _138_;
 wire _139_;
 wire _140_;
 wire _141_;
 wire _142_;
 wire _143_;
 wire _144_;
 wire _145_;
 wire _146_;
 wire _147_;
 wire _148_;
 wire _149_;
 wire _150_;
 wire _151_;
 wire _152_;
 wire _153_;
 wire _154_;
 wire _155_;
 wire _156_;
 wire _157_;
 wire _158_;
 wire _159_;
 wire _160_;
 wire _161_;
 wire _162_;
 wire _163_;
 wire _164_;
 wire _165_;
 wire _166_;
 wire _167_;
 wire _168_;
 wire _169_;
 wire _170_;
 wire _171_;
 wire _172_;
 wire _173_;
 wire _174_;
 wire _175_;
 wire _176_;
 wire _177_;
 wire _178_;
 wire _179_;
 wire _180_;
 wire _181_;
 wire _182_;
 wire _183_;
 wire _184_;
 wire _185_;
 wire _186_;
 wire _187_;
 wire _188_;
 wire _189_;
 wire _190_;
 wire _191_;
 wire _192_;
 wire _193_;
 wire _194_;

 INV_X1 _213_ (.A(G11),
    .ZN(_141_));
 INV_X1 _214_ (.A(G14),
    .ZN(_142_));
 INV_X1 _215_ (.A(G13),
    .ZN(_143_));
 INV_X1 _216_ (.A(G10),
    .ZN(_144_));
 INV_X1 _217_ (.A(_181_),
    .ZN(_145_));
 INV_X1 _218_ (.A(_183_),
    .ZN(_146_));
 INV_X1 _219_ (.A(_184_),
    .ZN(_147_));
 INV_X1 _220_ (.A(blif_reset_net),
    .ZN(_119_));
 XNOR2_X1 _221_ (.A(G1),
    .B(G23),
    .ZN(_148_));
 NOR2_X1 _222_ (.A1(G0),
    .A2(_148_),
    .ZN(_093_));
 NOR2_X1 _223_ (.A1(G14),
    .A2(_143_),
    .ZN(_149_));
 NOR2_X1 _224_ (.A1(G12),
    .A2(G11),
    .ZN(_150_));
 AOI21_X1 _225_ (.A(G15),
    .B1(_149_),
    .B2(_150_),
    .ZN(_151_));
 OR4_X1 _226_ (.A1(G12),
    .A2(_141_),
    .A3(G14),
    .A4(_143_),
    .ZN(_152_));
 AOI21_X1 _227_ (.A(G22),
    .B1(G15),
    .B2(_152_),
    .ZN(_153_));
 NOR2_X1 _228_ (.A1(_151_),
    .A2(_153_),
    .ZN(_154_));
 NOR3_X1 _229_ (.A1(G0),
    .A2(_151_),
    .A3(_153_),
    .ZN(_111_));
 NAND2_X1 _230_ (.A1(G12),
    .A2(G11),
    .ZN(_155_));
 OAI21_X1 _231_ (.A(_143_),
    .B1(_181_),
    .B2(_155_),
    .ZN(_156_));
 NOR3_X1 _232_ (.A1(G11),
    .A2(_144_),
    .A3(_146_),
    .ZN(_157_));
 NAND2_X1 _233_ (.A1(G11),
    .A2(G10),
    .ZN(_158_));
 NOR3_X1 _234_ (.A1(_143_),
    .A2(_183_),
    .A3(_158_),
    .ZN(_159_));
 NOR3_X1 _235_ (.A1(G0),
    .A2(_157_),
    .A3(_159_),
    .ZN(_160_));
 NAND2_X1 _236_ (.A1(_156_),
    .A2(_160_),
    .ZN(_161_));
 INV_X1 _237_ (.A(_161_),
    .ZN(_109_));
 NAND4_X1 _238_ (.A1(G14),
    .A2(G13),
    .A3(_145_),
    .A4(_150_),
    .ZN(_162_));
 NOR2_X1 _239_ (.A1(_143_),
    .A2(_144_),
    .ZN(_163_));
 AOI211_X1 _240_ (.A(G23),
    .B(G14),
    .C1(_150_),
    .C2(_163_),
    .ZN(_164_));
 AOI211_X1 _241_ (.A(G0),
    .B(_164_),
    .C1(G14),
    .C2(G23),
    .ZN(_165_));
 AND2_X1 _242_ (.A1(_162_),
    .A2(_165_),
    .ZN(_110_));
 NAND3_X1 _243_ (.A1(G12),
    .A2(G14),
    .A3(G19),
    .ZN(_166_));
 NOR3_X1 _244_ (.A1(_142_),
    .A2(G19),
    .A3(_184_),
    .ZN(_167_));
 AOI21_X1 _245_ (.A(G13),
    .B1(_150_),
    .B2(G14),
    .ZN(_168_));
 AOI21_X1 _246_ (.A(_167_),
    .B1(_168_),
    .B2(_166_),
    .ZN(_169_));
 MUX2_X1 _247_ (.A(_169_),
    .B(_181_),
    .S(_154_),
    .Z(_087_));
 NOR2_X1 _248_ (.A1(_142_),
    .A2(G21),
    .ZN(_170_));
 NOR2_X1 _249_ (.A1(G12),
    .A2(G13),
    .ZN(_171_));
 OAI22_X1 _250_ (.A1(G11),
    .A2(G14),
    .B1(G13),
    .B2(G12),
    .ZN(_172_));
 NOR4_X1 _251_ (.A1(_149_),
    .A2(_154_),
    .A3(_170_),
    .A4(_172_),
    .ZN(_090_));
 AOI21_X1 _252_ (.A(G13),
    .B1(G14),
    .B2(G12),
    .ZN(_173_));
 NOR2_X1 _253_ (.A1(_142_),
    .A2(G16),
    .ZN(_174_));
 NOR3_X1 _254_ (.A1(_154_),
    .A2(_173_),
    .A3(_174_),
    .ZN(_112_));
 NAND2_X1 _255_ (.A1(_184_),
    .A2(_150_),
    .ZN(_175_));
 AOI21_X1 _256_ (.A(_142_),
    .B1(_184_),
    .B2(_150_),
    .ZN(_176_));
 AOI21_X1 _257_ (.A(_176_),
    .B1(_155_),
    .B2(_142_),
    .ZN(_177_));
 NOR2_X1 _258_ (.A1(G17),
    .A2(_173_),
    .ZN(_178_));
 NOR4_X1 _259_ (.A1(_149_),
    .A2(_154_),
    .A3(_177_),
    .A4(_178_),
    .ZN(_113_));
 NOR2_X1 _260_ (.A1(G12),
    .A2(_144_),
    .ZN(_179_));
 AOI21_X1 _261_ (.A(_179_),
    .B1(_158_),
    .B2(G12),
    .ZN(_180_));
 NOR3_X1 _262_ (.A1(G0),
    .A2(_150_),
    .A3(_180_),
    .ZN(_108_));
 AOI21_X1 _263_ (.A(G13),
    .B1(_146_),
    .B2(G14),
    .ZN(_134_));
 OAI22_X1 _264_ (.A1(_185_),
    .A2(_175_),
    .B1(_134_),
    .B2(G18),
    .ZN(_135_));
 NOR3_X1 _265_ (.A1(_149_),
    .A2(_154_),
    .A3(_135_),
    .ZN(_114_));
 NOR3_X1 _266_ (.A1(G12),
    .A2(_141_),
    .A3(_147_),
    .ZN(_136_));
 OAI21_X1 _267_ (.A(G14),
    .B1(G20),
    .B2(_171_),
    .ZN(_137_));
 NOR2_X1 _268_ (.A1(_136_),
    .A2(_137_),
    .ZN(_138_));
 MUX2_X1 _269_ (.A(_138_),
    .B(_181_),
    .S(_154_),
    .Z(_088_));
 NOR2_X1 _270_ (.A1(G0),
    .A2(G10),
    .ZN(_106_));
 XNOR2_X1 _271_ (.A(G22),
    .B(G2),
    .ZN(_139_));
 NOR2_X1 _272_ (.A1(G0),
    .A2(_139_),
    .ZN(_091_));
 XNOR2_X1 _273_ (.A(G11),
    .B(G10),
    .ZN(_140_));
 AOI211_X1 _274_ (.A(G0),
    .B(_140_),
    .C1(_179_),
    .C2(_147_),
    .ZN(_107_));
 INV_X1 _275_ (.A(blif_reset_net),
    .ZN(_120_));
 INV_X1 _276_ (.A(blif_reset_net),
    .ZN(_121_));
 INV_X1 _277_ (.A(blif_reset_net),
    .ZN(_122_));
 INV_X1 _278_ (.A(blif_reset_net),
    .ZN(_123_));
 INV_X1 _279_ (.A(blif_reset_net),
    .ZN(_124_));
 INV_X1 _280_ (.A(blif_reset_net),
    .ZN(_125_));
 INV_X1 _281_ (.A(blif_reset_net),
    .ZN(_126_));
 INV_X1 _282_ (.A(blif_reset_net),
    .ZN(_127_));
 INV_X1 _283_ (.A(blif_reset_net),
    .ZN(_128_));
 INV_X1 _284_ (.A(blif_reset_net),
    .ZN(_129_));
 INV_X1 _285_ (.A(blif_reset_net),
    .ZN(_130_));
 INV_X1 _286_ (.A(blif_reset_net),
    .ZN(_131_));
 INV_X1 _287_ (.A(blif_reset_net),
    .ZN(_132_));
 DFFR_X1 _288_ (.D(_093_),
    .RN(_119_),
    .CK(blif_clk_net),
    .Q(G23),
    .QN(_194_));
 DFFR_X1 _289_ (.D(_091_),
    .RN(_120_),
    .CK(blif_clk_net),
    .Q(G22),
    .QN(_193_));
 DFFR_X1 _290_ (.D(_090_),
    .RN(_121_),
    .CK(blif_clk_net),
    .Q(G21),
    .QN(_192_));
 DFFR_X1 _291_ (.D(_088_),
    .RN(_122_),
    .CK(blif_clk_net),
    .Q(G20),
    .QN(_191_));
 DFFR_X1 _292_ (.D(_087_),
    .RN(_123_),
    .CK(blif_clk_net),
    .Q(G19),
    .QN(_190_));
 DFFR_X1 _293_ (.D(_114_),
    .RN(_124_),
    .CK(blif_clk_net),
    .Q(G18),
    .QN(_189_));
 DFFR_X1 _294_ (.D(_113_),
    .RN(_125_),
    .CK(blif_clk_net),
    .Q(G17),
    .QN(_188_));
 DFFR_X1 _295_ (.D(_112_),
    .RN(_126_),
    .CK(blif_clk_net),
    .Q(G16),
    .QN(_187_));
 DFFR_X1 _296_ (.D(_111_),
    .RN(_127_),
    .CK(blif_clk_net),
    .Q(G15),
    .QN(_186_));
 DFFR_X1 _297_ (.D(_110_),
    .RN(_128_),
    .CK(blif_clk_net),
    .Q(G14),
    .QN(_185_));
 DFFR_X1 _298_ (.D(_109_),
    .RN(_129_),
    .CK(blif_clk_net),
    .Q(G13),
    .QN(_184_));
 DFFR_X1 _299_ (.D(_108_),
    .RN(_130_),
    .CK(blif_clk_net),
    .Q(G12),
    .QN(_183_));
 DFFR_X1 _300_ (.D(_107_),
    .RN(_131_),
    .CK(blif_clk_net),
    .Q(G11),
    .QN(_182_));
 DFFR_X1 _301_ (.D(_106_),
    .RN(_132_),
    .CK(blif_clk_net),
    .Q(G10),
    .QN(_181_));
 assign G66 = G16;
 assign G67 = G17;
 assign G117 = G18;
 assign G118 = G19;
 assign G132 = G20;
 assign G133 = G21;
endmodule
