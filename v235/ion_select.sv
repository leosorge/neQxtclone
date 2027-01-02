// Legal selection: one ion or two ions that do not reuse the same DDS pair.
// The actual RTIO selector uses this exact module; high bits are checked by caller.
module ion_select235(input wire [11:0] ions,output wire valid);
 wire [11:0] remaining=ions & (ions-12'd1);
 wire [11:0] excess=remaining & (remaining-12'd1);
 assign valid=(ions!=0)&&(excess==0)&&((ions[5:0]&ions[11:6])==0);
endmodule
