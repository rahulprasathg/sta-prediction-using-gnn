module round_robin_arbiter (
	rst,
	clk,
	requests_i,
	grants_o
);
	reg _sv2v_0;
	parameter AGENTS_NUM = 4;
	input rst;
	input clk;
	input [AGENTS_NUM - 1:0] requests_i;
	output reg [AGENTS_NUM - 1:0] grants_o;
	localparam [31:0] AGENTS_PTR_SIZE = $clog2(AGENTS_NUM);
	reg [AGENTS_PTR_SIZE - 1:0] highest_priority;
	reg [AGENTS_PTR_SIZE - 1:0] highest_priority_next;
	always @(posedge clk or posedge rst)
		if (rst)
			highest_priority <= 0;
		else
			highest_priority <= highest_priority_next;
	always @(*) begin : sv2v_autoblock_1
		reg [0:1] _sv2v_jump;
		_sv2v_jump = 2'b00;
		if (_sv2v_0)
			;
		grants_o = {AGENTS_NUM {1'b0}};
		highest_priority_next = highest_priority;
		begin : sv2v_autoblock_2
			reg signed [31:0] i;
			begin : sv2v_autoblock_3
				reg signed [31:0] _sv2v_value_on_break;
				for (i = 0; i < AGENTS_NUM; i = i + 1)
					if (_sv2v_jump < 2'b10) begin
						_sv2v_jump = 2'b00;
						if (requests_i[(highest_priority + i) % AGENTS_NUM]) begin
							grants_o[(highest_priority + i) % AGENTS_NUM] = 1'b1;
							highest_priority_next = ((highest_priority + i) + 1) % AGENTS_NUM;
							_sv2v_jump = 2'b10;
						end
						_sv2v_value_on_break = i;
					end
				if (!(_sv2v_jump < 2'b10))
					i = _sv2v_value_on_break;
				if (_sv2v_jump != 2'b11)
					_sv2v_jump = 2'b00;
			end
		end
	end
	initial _sv2v_0 = 0;
endmodule
module separable_input_first_allocator (
	rst,
	clk,
	request_i,
	out_port_i,
	grant_o
);
	reg _sv2v_0;
	parameter VC_NUM = 2;
	input rst;
	input clk;
	localparam noc_params_PORT_NUM = 5;
	input [(5 * VC_NUM) - 1:0] request_i;
	input wire [((5 * VC_NUM) * 3) - 1:0] out_port_i;
	output reg [(5 * VC_NUM) - 1:0] grant_o;
	reg [24:0] out_request;
	wire [24:0] ip_grant;
	wire [(5 * VC_NUM) - 1:0] vc_grant;
	genvar _gv_in_arb_1;
	generate
		for (_gv_in_arb_1 = 0; _gv_in_arb_1 < noc_params_PORT_NUM; _gv_in_arb_1 = _gv_in_arb_1 + 1) begin : generate_input_round_robin_arbiters
			localparam in_arb = _gv_in_arb_1;
			round_robin_arbiter #(.AGENTS_NUM(VC_NUM)) round_robin_arbiter(
				.rst(rst),
				.clk(clk),
				.requests_i(request_i[in_arb * VC_NUM+:VC_NUM]),
				.grants_o(vc_grant[in_arb * VC_NUM+:VC_NUM])
			);
		end
	endgenerate
	genvar _gv_out_arb_1;
	generate
		for (_gv_out_arb_1 = 0; _gv_out_arb_1 < noc_params_PORT_NUM; _gv_out_arb_1 = _gv_out_arb_1 + 1) begin : generate_output_round_robin_arbiters
			localparam out_arb = _gv_out_arb_1;
			round_robin_arbiter #(.AGENTS_NUM(noc_params_PORT_NUM)) round_robin_arbiter(
				.rst(rst),
				.clk(clk),
				.requests_i(out_request[out_arb * 5+:5]),
				.grants_o(ip_grant[out_arb * 5+:5])
			);
		end
	endgenerate
	always @(*) begin : sv2v_autoblock_1
		reg [0:1] _sv2v_jump;
		_sv2v_jump = 2'b00;
		if (_sv2v_0)
			;
		out_request = {25 {1'b0}};
		grant_o = {noc_params_PORT_NUM * VC_NUM {1'b0}};
		begin : sv2v_autoblock_2
			reg signed [31:0] in_port;
			begin : sv2v_autoblock_3
				reg signed [31:0] _sv2v_value_on_break;
				for (in_port = 0; in_port < noc_params_PORT_NUM; in_port = in_port + 1)
					if (_sv2v_jump < 2'b10) begin
						_sv2v_jump = 2'b00;
						begin : sv2v_autoblock_4
							reg signed [31:0] in_vc;
							begin : sv2v_autoblock_5
								reg signed [31:0] _sv2v_value_on_break;
								reg [0:1] _sv2v_jump_1;
								_sv2v_jump_1 = _sv2v_jump;
								for (in_vc = 0; in_vc < VC_NUM; in_vc = in_vc + 1)
									if (_sv2v_jump < 2'b10) begin
										_sv2v_jump = 2'b00;
										if (vc_grant[(in_port * VC_NUM) + in_vc]) begin
											out_request[(out_port_i[((in_port * VC_NUM) + in_vc) * 3+:3] * 5) + in_port] = 1'b1;
											_sv2v_jump = 2'b10;
										end
										_sv2v_value_on_break = in_vc;
									end
								if (!(_sv2v_jump < 2'b10))
									in_vc = _sv2v_value_on_break;
								if (_sv2v_jump != 2'b11)
									_sv2v_jump = _sv2v_jump_1;
							end
						end
						_sv2v_value_on_break = in_port;
					end
				if (!(_sv2v_jump < 2'b10))
					in_port = _sv2v_value_on_break;
				if (_sv2v_jump != 2'b11)
					_sv2v_jump = 2'b00;
			end
		end
		if (_sv2v_jump == 2'b00) begin : sv2v_autoblock_6
			reg signed [31:0] out_port;
			begin : sv2v_autoblock_7
				reg signed [31:0] _sv2v_value_on_break;
				for (out_port = 0; out_port < noc_params_PORT_NUM; out_port = out_port + 1)
					if (_sv2v_jump < 2'b10) begin
						_sv2v_jump = 2'b00;
						begin : sv2v_autoblock_8
							reg signed [31:0] in_port;
							begin : sv2v_autoblock_9
								reg signed [31:0] _sv2v_value_on_break;
								reg [0:1] _sv2v_jump_1;
								_sv2v_jump_1 = _sv2v_jump;
								for (in_port = 0; in_port < noc_params_PORT_NUM; in_port = in_port + 1)
									if (_sv2v_jump < 2'b10) begin
										_sv2v_jump = 2'b00;
										begin : sv2v_autoblock_10
											reg signed [31:0] in_vc;
											begin : sv2v_autoblock_11
												reg signed [31:0] _sv2v_value_on_break;
												reg [0:1] _sv2v_jump_2;
												_sv2v_jump_2 = _sv2v_jump;
												for (in_vc = 0; in_vc < VC_NUM; in_vc = in_vc + 1)
													if (_sv2v_jump < 2'b10) begin
														_sv2v_jump = 2'b00;
														if (ip_grant[(out_port * 5) + in_port] & vc_grant[(in_port * VC_NUM) + in_vc]) begin
															grant_o[(in_port * VC_NUM) + in_vc] = 1'b1;
															_sv2v_jump = 2'b10;
														end
														_sv2v_value_on_break = in_vc;
													end
												if (!(_sv2v_jump < 2'b10))
													in_vc = _sv2v_value_on_break;
												if (_sv2v_jump != 2'b11)
													_sv2v_jump = _sv2v_jump_2;
											end
										end
										_sv2v_value_on_break = in_port;
									end
								if (!(_sv2v_jump < 2'b10))
									in_port = _sv2v_value_on_break;
								if (_sv2v_jump != 2'b11)
									_sv2v_jump = _sv2v_jump_1;
							end
						end
						_sv2v_value_on_break = out_port;
					end
				if (!(_sv2v_jump < 2'b10))
					out_port = _sv2v_value_on_break;
				if (_sv2v_jump != 2'b11)
					_sv2v_jump = 2'b00;
			end
		end
	end
	initial _sv2v_0 = 0;
endmodule
module circular_buffer (
	data_i,
	read_i,
	write_i,
	rst,
	clk,
	data_o,
	is_full_o,
	is_empty_o,
	on_off_o
);
	reg _sv2v_0;
	parameter BUFFER_SIZE = 8;
	localparam noc_params_MESH_SIZE_X = 5;
	localparam noc_params_DEST_ADDR_SIZE_X = 3;
	localparam noc_params_MESH_SIZE_Y = 5;
	localparam noc_params_DEST_ADDR_SIZE_Y = 3;
	localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
	localparam noc_params_FLIT_DATA_SIZE = 22;
	input wire [23:0] data_i;
	input read_i;
	input write_i;
	input rst;
	input clk;
	output reg [23:0] data_o;
	output reg is_full_o;
	output reg is_empty_o;
	output reg on_off_o;
	localparam ON_OFF_LATENCY = 2;
	localparam [31:0] POINTER_SIZE = $clog2(BUFFER_SIZE);
	reg [23:0] memory [BUFFER_SIZE - 1:0];
	reg [POINTER_SIZE - 1:0] read_ptr;
	reg [POINTER_SIZE - 1:0] write_ptr;
	reg [POINTER_SIZE - 1:0] read_ptr_next;
	reg [POINTER_SIZE - 1:0] write_ptr_next;
	reg is_full_next;
	reg is_empty_next;
	reg on_off_next;
	reg [POINTER_SIZE:0] num_flits;
	reg [POINTER_SIZE:0] num_flits_next;
	always @(posedge clk or posedge rst)
		if (rst) begin
			read_ptr <= 0;
			write_ptr <= 0;
			num_flits <= 0;
			is_full_o <= 0;
			is_empty_o <= 1;
			on_off_o <= 1;
		end
		else begin
			read_ptr <= read_ptr_next;
			write_ptr <= write_ptr_next;
			num_flits <= num_flits_next;
			is_full_o <= is_full_next;
			is_empty_o <= is_empty_next;
			on_off_o <= on_off_next;
			if (((~read_i & write_i) & ~is_full_o) | (read_i & write_i))
				memory[write_ptr] <= data_i;
		end
	function [POINTER_SIZE - 1:0] increase_ptr;
		input reg [POINTER_SIZE - 1:0] ptr;
		if (ptr == (BUFFER_SIZE - 1))
			increase_ptr = 0;
		else
			increase_ptr = ptr + 1;
	endfunction
	task update_empty_on_read;
		if (read_ptr_next == write_ptr)
			is_empty_next = 1;
		else
			is_empty_next = 0;
	endtask
	task update_full_on_write;
		if (write_ptr_next == read_ptr)
			is_full_next = 1;
		else
			is_full_next = 0;
	endtask
	always @(on_off_o or num_flits_next or num_flits_next or num_flits or num_flits_next or num_flits_next or num_flits or num_flits or is_empty_o or is_full_o or write_ptr or read_ptr or num_flits or is_empty_o or is_full_o or write_ptr or read_ptr or is_empty_o or write_i or read_i or num_flits or read_ptr or write_ptr_next or write_ptr or read_ptr or is_full_o or write_i or read_i or num_flits or write_ptr or read_ptr_next or write_ptr or read_ptr or is_empty_o or write_i or read_i or read_ptr or memory or _sv2v_0) begin
		if (_sv2v_0)
			;
		data_o = memory[read_ptr];
		if ((read_i & ~write_i) & ~is_empty_o) begin : read_not_empty
			read_ptr_next = increase_ptr(read_ptr);
			write_ptr_next = write_ptr;
			is_full_next = 0;
			update_empty_on_read;
			num_flits_next = num_flits - 1;
		end
		else if ((~read_i & write_i) & ~is_full_o) begin : write_not_full
			read_ptr_next = read_ptr;
			write_ptr_next = increase_ptr(write_ptr);
			update_full_on_write;
			is_empty_next = 0;
			num_flits_next = num_flits + 1;
		end
		else if ((read_i & write_i) & ~is_empty_o) begin : read_write_not_empty
			read_ptr_next = increase_ptr(read_ptr);
			write_ptr_next = increase_ptr(write_ptr);
			is_full_next = is_full_o;
			is_empty_next = is_empty_o;
			num_flits_next = num_flits;
		end
		else begin : do_nothing
			read_ptr_next = read_ptr;
			write_ptr_next = write_ptr;
			is_full_next = is_full_o;
			is_empty_next = is_empty_o;
			num_flits_next = num_flits;
		end
		begin : update_on_off_flag
			if ((num_flits > num_flits_next) & (num_flits_next < ON_OFF_LATENCY))
				on_off_next = 1;
			else if ((num_flits < num_flits_next) & (num_flits_next > (BUFFER_SIZE - ON_OFF_LATENCY)))
				on_off_next = 0;
			else
				on_off_next = on_off_o;
		end
	end
	initial _sv2v_0 = 0;
endmodule
module input_buffer (
	data_i,
	read_i,
	write_i,
	vc_new_i,
	vc_valid_i,
	out_port_i,
	rst,
	clk,
	data_o,
	is_full_o,
	is_empty_o,
	on_off_o,
	out_port_o,
	vc_request_o,
	switch_request_o,
	vc_allocatable_o,
	downstream_vc_o,
	error_o
);
	reg _sv2v_0;
	parameter BUFFER_SIZE = 8;
	localparam noc_params_MESH_SIZE_X = 5;
	localparam noc_params_DEST_ADDR_SIZE_X = 3;
	localparam noc_params_MESH_SIZE_Y = 5;
	localparam noc_params_DEST_ADDR_SIZE_Y = 3;
	localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
	localparam noc_params_FLIT_DATA_SIZE = 22;
	input wire [23:0] data_i;
	input read_i;
	input write_i;
	localparam noc_params_VC_NUM = 2;
	localparam noc_params_VC_SIZE = 1;
	input [0:0] vc_new_i;
	input vc_valid_i;
	input wire [2:0] out_port_i;
	input rst;
	input clk;
	output reg [24:0] data_o;
	output wire is_full_o;
	output wire is_empty_o;
	output wire on_off_o;
	output reg [2:0] out_port_o;
	output reg vc_request_o;
	output reg switch_request_o;
	output reg vc_allocatable_o;
	output reg [0:0] downstream_vc_o;
	output reg error_o;
	reg [1:0] ss;
	reg [1:0] ss_next;
	reg [0:0] downstream_vc_next;
	reg read_cmd;
	reg write_cmd;
	reg end_packet;
	reg end_packet_next;
	reg vc_allocatable_next;
	reg error_next;
	wire [23:0] read_flit;
	reg [2:0] out_port_next;
	circular_buffer #(.BUFFER_SIZE(BUFFER_SIZE)) circular_buffer(
		.data_i(data_i),
		.read_i(read_cmd),
		.write_i(write_cmd),
		.rst(rst),
		.clk(clk),
		.data_o(read_flit),
		.is_full_o(is_full_o),
		.is_empty_o(is_empty_o),
		.on_off_o(on_off_o)
	);
	always @(posedge clk or posedge rst)
		if (rst) begin
			ss <= 2'd0;
			out_port_o <= 3'd0;
			downstream_vc_o <= 0;
			end_packet <= 0;
			vc_allocatable_o <= 0;
			error_o <= 0;
		end
		else begin
			ss <= ss_next;
			out_port_o <= out_port_next;
			downstream_vc_o <= downstream_vc_next;
			end_packet <= end_packet_next;
			vc_allocatable_o <= vc_allocatable_next;
			error_o <= error_next;
		end
	always @(*) begin
		if (_sv2v_0)
			;
		data_o[24-:2] = read_flit[23-:2];
		data_o[22] = downstream_vc_o;
		data_o[21-:22] = read_flit[21-:22];
		ss_next = ss;
		out_port_next = out_port_o;
		downstream_vc_next = downstream_vc_o;
		read_cmd = 0;
		write_cmd = 0;
		end_packet_next = end_packet;
		error_next = 0;
		vc_request_o = 0;
		switch_request_o = 0;
		vc_allocatable_next = 0;
		(* full_case, parallel_case *)
		case (ss)
			2'd0: begin
				if ((((data_i[23-:2] == 2'd0) | (data_i[23-:2] == 2'd3)) & write_i) & is_empty_o) begin
					ss_next = 2'd1;
					out_port_next = out_port_i;
					write_cmd = 1;
				end
				if (((vc_valid_i | read_i) | (((data_i[23-:2] == 2'd1) | (data_i[23-:2] == 2'd2)) & write_i)) | ~is_empty_o)
					error_next = 1;
				if (write_i & (data_i[23-:2] == 2'd3))
					end_packet_next = 1;
			end
			2'd1: begin
				if (vc_valid_i) begin
					ss_next = 2'd2;
					downstream_vc_next = vc_new_i;
				end
				vc_request_o = 1;
				if ((write_i & ((data_i[23-:2] == 2'd1) | (data_i[23-:2] == 2'd2))) & ~end_packet)
					write_cmd = 1;
				if ((write_i & ((end_packet | (data_i[23-:2] == 2'd0)) | (data_i[23-:2] == 2'd3))) | read_i)
					error_next = 1;
				if (write_i & (data_i[23-:2] == 2'd2))
					end_packet_next = 1;
			end
			2'd2: begin
				if (read_i & ((data_o[24-:2] == 2'd2) | (data_o[24-:2] == 2'd3))) begin
					ss_next = 2'd0;
					vc_allocatable_next = 1;
					end_packet_next = 0;
				end
				if (~is_empty_o)
					switch_request_o = 1;
				read_cmd = read_i;
				if ((write_i & ((data_i[23-:2] == 2'd1) | (data_i[23-:2] == 2'd2))) & ~end_packet)
					write_cmd = 1;
				if ((write_i & ((end_packet | (data_i[23-:2] == 2'd0)) | (data_i[23-:2] == 2'd3))) | vc_valid_i)
					error_next = 1;
				if (write_i & (data_i[23-:2] == 2'd2))
					end_packet_next = 1;
			end
			default: begin
				ss_next = 2'd0;
				vc_allocatable_next = 1;
				error_next = 1;
				end_packet_next = 0;
			end
		endcase
	end
	initial _sv2v_0 = 0;
endmodule
module input_port (
	data_i,
	valid_flit_i,
	rst,
	clk,
	sa_sel_vc_i,
	va_new_vc_i,
	va_valid_i,
	sa_valid_i,
	xb_flit_o,
	is_on_off_o,
	is_allocatable_vc_o,
	va_request_o,
	sa_request_o,
	sa_downstream_vc_o,
	out_port_o,
	is_full_o,
	is_empty_o,
	error_o
);
	reg _sv2v_0;
	parameter BUFFER_SIZE = 8;
	localparam noc_params_MESH_SIZE_X = 5;
	parameter X_CURRENT = 2;
	localparam noc_params_MESH_SIZE_Y = 5;
	parameter Y_CURRENT = 2;
	localparam noc_params_DEST_ADDR_SIZE_X = 3;
	localparam noc_params_DEST_ADDR_SIZE_Y = 3;
	localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
	localparam noc_params_FLIT_DATA_SIZE = 22;
	localparam noc_params_VC_NUM = 2;
	localparam noc_params_VC_SIZE = 1;
	input wire [24:0] data_i;
	input valid_flit_i;
	input rst;
	input clk;
	input [0:0] sa_sel_vc_i;
	input [1:0] va_new_vc_i;
	input [1:0] va_valid_i;
	input sa_valid_i;
	output reg [24:0] xb_flit_o;
	output wire [1:0] is_on_off_o;
	output wire [1:0] is_allocatable_vc_o;
	output wire [1:0] va_request_o;
	output wire [1:0] sa_request_o;
	output wire [1:0] sa_downstream_vc_o;
	output wire [5:0] out_port_o;
	output wire [1:0] is_full_o;
	output wire [1:0] is_empty_o;
	output wire [1:0] error_o;
	reg [23:0] data_cmd;
	wire [49:0] data_out;
	wire [2:0] out_port_cmd;
	reg [1:0] read_cmd;
	reg [1:0] write_cmd;
	genvar _gv_vc_1;
	generate
		for (_gv_vc_1 = 0; _gv_vc_1 < noc_params_VC_NUM; _gv_vc_1 = _gv_vc_1 + 1) begin : generate_virtual_channels
			localparam vc = _gv_vc_1;
			input_buffer #(.BUFFER_SIZE(BUFFER_SIZE)) input_buffer(
				.data_i(data_cmd),
				.read_i(read_cmd[vc]),
				.write_i(write_cmd[vc]),
				.vc_new_i(va_new_vc_i[vc+:1]),
				.vc_valid_i(va_valid_i[vc]),
				.out_port_i(out_port_cmd),
				.rst(rst),
				.clk(clk),
				.data_o(data_out[vc * 25+:25]),
				.is_full_o(is_full_o[vc]),
				.is_empty_o(is_empty_o[vc]),
				.on_off_o(is_on_off_o[vc]),
				.out_port_o(out_port_o[vc * 3+:3]),
				.vc_request_o(va_request_o[vc]),
				.switch_request_o(sa_request_o[vc]),
				.vc_allocatable_o(is_allocatable_vc_o[vc]),
				.downstream_vc_o(sa_downstream_vc_o[vc+:1]),
				.error_o(error_o[vc])
			);
		end
	endgenerate
	rc_unit #(
		.X_CURRENT(X_CURRENT),
		.Y_CURRENT(Y_CURRENT),
		.DEST_ADDR_SIZE_X(noc_params_DEST_ADDR_SIZE_X),
		.DEST_ADDR_SIZE_Y(noc_params_DEST_ADDR_SIZE_Y)
	) rc_unit(
		.x_dest_i(data_i[21-:3]),
		.y_dest_i(data_i[18-:3]),
		.out_port_o(out_port_cmd)
	);
	always @(*) begin
		if (_sv2v_0)
			;
		data_cmd[23-:2] = data_i[24-:2];
		data_cmd[21-:22] = data_i[21-:22];
		write_cmd = {noc_params_VC_NUM {1'b0}};
		if (valid_flit_i)
			write_cmd[data_i[22]] = 1;
		read_cmd = {noc_params_VC_NUM {1'b0}};
		if (sa_valid_i)
			read_cmd[sa_sel_vc_i] = 1;
		xb_flit_o = data_out[sa_sel_vc_i * 25+:25];
	end
	initial _sv2v_0 = 0;
endmodule
module rc_unit (
	x_dest_i,
	y_dest_i,
	out_port_o
);
	reg _sv2v_0;
	parameter X_CURRENT = 0;
	parameter Y_CURRENT = 0;
	parameter DEST_ADDR_SIZE_X = 4;
	parameter DEST_ADDR_SIZE_Y = 4;
	input wire [DEST_ADDR_SIZE_X - 1:0] x_dest_i;
	input wire [DEST_ADDR_SIZE_Y - 1:0] y_dest_i;
	output reg [2:0] out_port_o;
	wire signed [DEST_ADDR_SIZE_X - 1:0] x_offset;
	wire signed [DEST_ADDR_SIZE_Y - 1:0] y_offset;
	assign x_offset = x_dest_i - X_CURRENT;
	assign y_offset = y_dest_i - Y_CURRENT;
	always @(*) begin
		if (_sv2v_0)
			;
		if (x_offset < 0)
			out_port_o = 3'd3;
		else if (x_offset > 0)
			out_port_o = 3'd4;
		else if ((x_offset == 0) & (y_offset < 0))
			out_port_o = 3'd1;
		else if ((x_offset == 0) & (y_offset > 0))
			out_port_o = 3'd2;
		else
			out_port_o = 3'd0;
	end
	initial _sv2v_0 = 0;
endmodule
module external_router (
	clk,
	rst,
	data_in,
	valid_in,
	onoff_in,
	alloc_in,
	data_out,
	valid_out,
	onoff_out,
	alloc_out,
	error_out
);
	input clk;
	input rst;
	input [124:0] data_in;
	input [4:0] valid_in;
	input [9:0] onoff_in;
	input [9:0] alloc_in;
	output wire [124:0] data_out;
	output wire [4:0] valid_out;
	output wire [9:0] onoff_out;
	output wire [9:0] alloc_out;
	output wire [9:0] error_out;
	wire [9:0] errors;
	generate
		if (1) begin : local_up
			localparam noc_params_MESH_SIZE_X = 5;
			localparam noc_params_DEST_ADDR_SIZE_X = 3;
			localparam noc_params_MESH_SIZE_Y = 5;
			localparam noc_params_DEST_ADDR_SIZE_Y = 3;
			localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
			localparam noc_params_FLIT_DATA_SIZE = 22;
			localparam noc_params_VC_NUM = 2;
			localparam noc_params_VC_SIZE = 1;
			reg [24:0] data;
			reg is_valid;
			wire [1:0] is_on_off;
			wire [1:0] is_allocatable;
		end
		if (1) begin : local_down
			localparam noc_params_MESH_SIZE_X = 5;
			localparam noc_params_DEST_ADDR_SIZE_X = 3;
			localparam noc_params_MESH_SIZE_Y = 5;
			localparam noc_params_DEST_ADDR_SIZE_Y = 3;
			localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
			localparam noc_params_FLIT_DATA_SIZE = 22;
			localparam noc_params_VC_NUM = 2;
			localparam noc_params_VC_SIZE = 1;
			wire [24:0] data;
			wire is_valid;
			reg [1:0] is_on_off;
			reg [1:0] is_allocatable;
		end
	endgenerate
	assign local_down.data = data_in[0+:25];
	assign local_down.is_valid = valid_in[0];
	assign onoff_out[0+:2] = local_down.is_on_off;
	assign alloc_out[0+:2] = local_down.is_allocatable;
	assign data_out[0+:25] = local_up.data;
	assign valid_out[0] = local_up.is_valid;
	assign local_up.is_on_off = onoff_in[0+:2];
	assign local_up.is_allocatable = alloc_in[0+:2];
	assign error_out[0+:2] = errors[0+:2];
	generate
		if (1) begin : north_up
			localparam noc_params_MESH_SIZE_X = 5;
			localparam noc_params_DEST_ADDR_SIZE_X = 3;
			localparam noc_params_MESH_SIZE_Y = 5;
			localparam noc_params_DEST_ADDR_SIZE_Y = 3;
			localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
			localparam noc_params_FLIT_DATA_SIZE = 22;
			localparam noc_params_VC_NUM = 2;
			localparam noc_params_VC_SIZE = 1;
			reg [24:0] data;
			reg is_valid;
			wire [1:0] is_on_off;
			wire [1:0] is_allocatable;
		end
		if (1) begin : north_down
			localparam noc_params_MESH_SIZE_X = 5;
			localparam noc_params_DEST_ADDR_SIZE_X = 3;
			localparam noc_params_MESH_SIZE_Y = 5;
			localparam noc_params_DEST_ADDR_SIZE_Y = 3;
			localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
			localparam noc_params_FLIT_DATA_SIZE = 22;
			localparam noc_params_VC_NUM = 2;
			localparam noc_params_VC_SIZE = 1;
			wire [24:0] data;
			wire is_valid;
			reg [1:0] is_on_off;
			reg [1:0] is_allocatable;
		end
	endgenerate
	assign north_down.data = data_in[25+:25];
	assign north_down.is_valid = valid_in[1];
	assign onoff_out[2+:2] = north_down.is_on_off;
	assign alloc_out[2+:2] = north_down.is_allocatable;
	assign data_out[25+:25] = north_up.data;
	assign valid_out[1] = north_up.is_valid;
	assign north_up.is_on_off = onoff_in[2+:2];
	assign north_up.is_allocatable = alloc_in[2+:2];
	assign error_out[2+:2] = errors[2+:2];
	generate
		if (1) begin : south_up
			localparam noc_params_MESH_SIZE_X = 5;
			localparam noc_params_DEST_ADDR_SIZE_X = 3;
			localparam noc_params_MESH_SIZE_Y = 5;
			localparam noc_params_DEST_ADDR_SIZE_Y = 3;
			localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
			localparam noc_params_FLIT_DATA_SIZE = 22;
			localparam noc_params_VC_NUM = 2;
			localparam noc_params_VC_SIZE = 1;
			reg [24:0] data;
			reg is_valid;
			wire [1:0] is_on_off;
			wire [1:0] is_allocatable;
		end
		if (1) begin : south_down
			localparam noc_params_MESH_SIZE_X = 5;
			localparam noc_params_DEST_ADDR_SIZE_X = 3;
			localparam noc_params_MESH_SIZE_Y = 5;
			localparam noc_params_DEST_ADDR_SIZE_Y = 3;
			localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
			localparam noc_params_FLIT_DATA_SIZE = 22;
			localparam noc_params_VC_NUM = 2;
			localparam noc_params_VC_SIZE = 1;
			wire [24:0] data;
			wire is_valid;
			reg [1:0] is_on_off;
			reg [1:0] is_allocatable;
		end
	endgenerate
	assign south_down.data = data_in[50+:25];
	assign south_down.is_valid = valid_in[2];
	assign onoff_out[4+:2] = south_down.is_on_off;
	assign alloc_out[4+:2] = south_down.is_allocatable;
	assign data_out[50+:25] = south_up.data;
	assign valid_out[2] = south_up.is_valid;
	assign south_up.is_on_off = onoff_in[4+:2];
	assign south_up.is_allocatable = alloc_in[4+:2];
	assign error_out[4+:2] = errors[4+:2];
	generate
		if (1) begin : west_up
			localparam noc_params_MESH_SIZE_X = 5;
			localparam noc_params_DEST_ADDR_SIZE_X = 3;
			localparam noc_params_MESH_SIZE_Y = 5;
			localparam noc_params_DEST_ADDR_SIZE_Y = 3;
			localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
			localparam noc_params_FLIT_DATA_SIZE = 22;
			localparam noc_params_VC_NUM = 2;
			localparam noc_params_VC_SIZE = 1;
			reg [24:0] data;
			reg is_valid;
			wire [1:0] is_on_off;
			wire [1:0] is_allocatable;
		end
		if (1) begin : west_down
			localparam noc_params_MESH_SIZE_X = 5;
			localparam noc_params_DEST_ADDR_SIZE_X = 3;
			localparam noc_params_MESH_SIZE_Y = 5;
			localparam noc_params_DEST_ADDR_SIZE_Y = 3;
			localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
			localparam noc_params_FLIT_DATA_SIZE = 22;
			localparam noc_params_VC_NUM = 2;
			localparam noc_params_VC_SIZE = 1;
			wire [24:0] data;
			wire is_valid;
			reg [1:0] is_on_off;
			reg [1:0] is_allocatable;
		end
	endgenerate
	assign west_down.data = data_in[75+:25];
	assign west_down.is_valid = valid_in[3];
	assign onoff_out[6+:2] = west_down.is_on_off;
	assign alloc_out[6+:2] = west_down.is_allocatable;
	assign data_out[75+:25] = west_up.data;
	assign valid_out[3] = west_up.is_valid;
	assign west_up.is_on_off = onoff_in[6+:2];
	assign west_up.is_allocatable = alloc_in[6+:2];
	assign error_out[6+:2] = errors[6+:2];
	generate
		if (1) begin : east_up
			localparam noc_params_MESH_SIZE_X = 5;
			localparam noc_params_DEST_ADDR_SIZE_X = 3;
			localparam noc_params_MESH_SIZE_Y = 5;
			localparam noc_params_DEST_ADDR_SIZE_Y = 3;
			localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
			localparam noc_params_FLIT_DATA_SIZE = 22;
			localparam noc_params_VC_NUM = 2;
			localparam noc_params_VC_SIZE = 1;
			reg [24:0] data;
			reg is_valid;
			wire [1:0] is_on_off;
			wire [1:0] is_allocatable;
		end
		if (1) begin : east_down
			localparam noc_params_MESH_SIZE_X = 5;
			localparam noc_params_DEST_ADDR_SIZE_X = 3;
			localparam noc_params_MESH_SIZE_Y = 5;
			localparam noc_params_DEST_ADDR_SIZE_Y = 3;
			localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
			localparam noc_params_FLIT_DATA_SIZE = 22;
			localparam noc_params_VC_NUM = 2;
			localparam noc_params_VC_SIZE = 1;
			wire [24:0] data;
			wire is_valid;
			reg [1:0] is_on_off;
			reg [1:0] is_allocatable;
		end
	endgenerate
	assign east_down.data = data_in[100+:25];
	assign east_down.is_valid = valid_in[4];
	assign onoff_out[8+:2] = east_down.is_on_off;
	assign alloc_out[8+:2] = east_down.is_allocatable;
	assign data_out[100+:25] = east_up.data;
	assign valid_out[4] = east_up.is_valid;
	assign east_up.is_on_off = onoff_in[8+:2];
	assign east_up.is_allocatable = alloc_in[8+:2];
	assign error_out[8+:2] = errors[8+:2];
	localparam _param_E6A51_BUFFER_SIZE = 8;
	localparam _param_E6A51_X_CURRENT = 2;
	localparam _param_E6A51_Y_CURRENT = 2;
	generate
		if (1) begin : dut
			reg _sv2v_0;
			localparam BUFFER_SIZE = _param_E6A51_BUFFER_SIZE;
			localparam noc_params_MESH_SIZE_X = 5;
			localparam X_CURRENT = _param_E6A51_X_CURRENT;
			localparam noc_params_MESH_SIZE_Y = 5;
			localparam Y_CURRENT = _param_E6A51_Y_CURRENT;
			wire clk;
			wire rst;
			localparam noc_params_PORT_NUM = 5;
			localparam noc_params_VC_NUM = 2;
			wire [9:0] error_o;
			localparam noc_params_DEST_ADDR_SIZE_X = 3;
			localparam noc_params_DEST_ADDR_SIZE_Y = 3;
			localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
			localparam noc_params_FLIT_DATA_SIZE = 22;
			localparam noc_params_VC_SIZE = 1;
			wire [124:0] data_out;
			wire [4:0] is_valid_out;
			reg [9:0] is_on_off_in;
			reg [9:0] is_allocatable_in;
			reg [124:0] data_in;
			reg [4:0] is_valid_in;
			wire [9:0] is_on_off_out;
			wire [9:0] is_allocatable_out;
			always @(*) begin
				if (_sv2v_0)
					;
				external_router.local_up.data = data_out[3'd0 * 25+:25];
				external_router.north_up.data = data_out[3'd1 * 25+:25];
				external_router.south_up.data = data_out[3'd2 * 25+:25];
				external_router.west_up.data = data_out[3'd3 * 25+:25];
				external_router.east_up.data = data_out[3'd4 * 25+:25];
				external_router.local_up.is_valid = is_valid_out[3'd0];
				external_router.north_up.is_valid = is_valid_out[3'd1];
				external_router.south_up.is_valid = is_valid_out[3'd2];
				external_router.west_up.is_valid = is_valid_out[3'd3];
				external_router.east_up.is_valid = is_valid_out[3'd4];
				is_on_off_in[3'd0 * 2+:2] = external_router.local_up.is_on_off;
				is_on_off_in[3'd1 * 2+:2] = external_router.north_up.is_on_off;
				is_on_off_in[3'd2 * 2+:2] = external_router.south_up.is_on_off;
				is_on_off_in[3'd3 * 2+:2] = external_router.west_up.is_on_off;
				is_on_off_in[3'd4 * 2+:2] = external_router.east_up.is_on_off;
				is_allocatable_in[3'd0 * 2+:2] = external_router.local_up.is_allocatable;
				is_allocatable_in[3'd1 * 2+:2] = external_router.north_up.is_allocatable;
				is_allocatable_in[3'd2 * 2+:2] = external_router.south_up.is_allocatable;
				is_allocatable_in[3'd3 * 2+:2] = external_router.west_up.is_allocatable;
				is_allocatable_in[3'd4 * 2+:2] = external_router.east_up.is_allocatable;
				data_in[3'd0 * 25+:25] = external_router.local_down.data;
				data_in[3'd1 * 25+:25] = external_router.north_down.data;
				data_in[3'd2 * 25+:25] = external_router.south_down.data;
				data_in[3'd3 * 25+:25] = external_router.west_down.data;
				data_in[3'd4 * 25+:25] = external_router.east_down.data;
				is_valid_in[3'd0] = external_router.local_down.is_valid;
				is_valid_in[3'd1] = external_router.north_down.is_valid;
				is_valid_in[3'd2] = external_router.south_down.is_valid;
				is_valid_in[3'd3] = external_router.west_down.is_valid;
				is_valid_in[3'd4] = external_router.east_down.is_valid;
				external_router.local_down.is_on_off = is_on_off_out[3'd0 * 2+:2];
				external_router.north_down.is_on_off = is_on_off_out[3'd1 * 2+:2];
				external_router.south_down.is_on_off = is_on_off_out[3'd2 * 2+:2];
				external_router.west_down.is_on_off = is_on_off_out[3'd3 * 2+:2];
				external_router.east_down.is_on_off = is_on_off_out[3'd4 * 2+:2];
				external_router.local_down.is_allocatable = is_allocatable_out[3'd0 * 2+:2];
				external_router.north_down.is_allocatable = is_allocatable_out[3'd1 * 2+:2];
				external_router.south_down.is_allocatable = is_allocatable_out[3'd2 * 2+:2];
				external_router.west_down.is_allocatable = is_allocatable_out[3'd3 * 2+:2];
				external_router.east_down.is_allocatable = is_allocatable_out[3'd4 * 2+:2];
			end
			if (1) begin : ib2xbar_if
				localparam noc_params_PORT_NUM = 5;
				localparam noc_params_MESH_SIZE_X = 5;
				localparam noc_params_DEST_ADDR_SIZE_X = 3;
				localparam noc_params_MESH_SIZE_Y = 5;
				localparam noc_params_DEST_ADDR_SIZE_Y = 3;
				localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
				localparam noc_params_FLIT_DATA_SIZE = 22;
				localparam noc_params_VC_NUM = 2;
				localparam noc_params_VC_SIZE = 1;
				wire [24:0] flit [4:0];
			end
			if (1) begin : ib2sa_if
				localparam noc_params_PORT_NUM = 5;
				localparam noc_params_VC_NUM = 2;
				wire [29:0] out_port;
				localparam noc_params_VC_SIZE = 1;
				reg [0:0] vc_sel [4:0];
				reg valid_sel [4:0];
				wire [1:0] downstream_vc [4:0];
				wire [1:0] switch_request [4:0];
			end
			if (1) begin : ib2va_if
				localparam noc_params_PORT_NUM = 5;
				localparam noc_params_VC_NUM = 2;
				localparam noc_params_VC_SIZE = 1;
				reg [1:0] vc_new [4:0];
				reg [1:0] vc_valid [4:0];
				wire [1:0] vc_request [4:0];
				wire [29:0] out_port;
			end
			if (1) begin : sa2xbar_if
				localparam noc_params_PORT_NUM = 5;
				localparam noc_params_PORT_SIZE = 3;
				reg [2:0] input_vc_sel [4:0];
			end
			localparam _param_59A85_BUFFER_SIZE = BUFFER_SIZE;
			localparam _param_59A85_X_CURRENT = X_CURRENT;
			localparam _param_59A85_Y_CURRENT = Y_CURRENT;
			if (1) begin : input_block
				localparam PORT_NUM = 5;
				localparam BUFFER_SIZE = _param_59A85_BUFFER_SIZE;
				localparam noc_params_MESH_SIZE_X = 5;
				localparam X_CURRENT = _param_59A85_X_CURRENT;
				localparam noc_params_MESH_SIZE_Y = 5;
				localparam Y_CURRENT = _param_59A85_Y_CURRENT;
				localparam noc_params_DEST_ADDR_SIZE_X = 3;
				localparam noc_params_DEST_ADDR_SIZE_Y = 3;
				localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
				localparam noc_params_FLIT_DATA_SIZE = 22;
				localparam noc_params_VC_NUM = 2;
				localparam noc_params_VC_SIZE = 1;
				wire [124:0] data_i;
				wire [4:0] valid_flit_i;
				wire rst;
				wire clk;
				wire [9:0] on_off_o;
				wire [9:0] vc_allocatable_o;
				wire [9:0] error_o;
				wire [1:0] is_full [4:0];
				wire [1:0] is_empty [4:0];
				wire [29:0] out_port;
				assign external_router.dut.ib2va_if.out_port = out_port;
				assign external_router.dut.ib2sa_if.out_port = out_port;
				genvar _gv_ip_1;
				for (_gv_ip_1 = 0; _gv_ip_1 < PORT_NUM; _gv_ip_1 = _gv_ip_1 + 1) begin : generate_input_ports
					localparam ip = _gv_ip_1;
					input_port #(
						.BUFFER_SIZE(BUFFER_SIZE),
						.X_CURRENT(X_CURRENT),
						.Y_CURRENT(Y_CURRENT)
					) input_port(
						.data_i(data_i[ip * 25+:25]),
						.valid_flit_i(valid_flit_i[ip]),
						.rst(rst),
						.clk(clk),
						.sa_sel_vc_i(external_router.dut.ib2sa_if.vc_sel[ip]),
						.va_new_vc_i(external_router.dut.ib2va_if.vc_new[ip]),
						.va_valid_i(external_router.dut.ib2va_if.vc_valid[ip]),
						.sa_valid_i(external_router.dut.ib2sa_if.valid_sel[ip]),
						.xb_flit_o(external_router.dut.ib2xbar_if.flit[ip]),
						.is_on_off_o(on_off_o[ip * 2+:2]),
						.is_allocatable_vc_o(vc_allocatable_o[ip * 2+:2]),
						.va_request_o(external_router.dut.ib2va_if.vc_request[ip]),
						.sa_request_o(external_router.dut.ib2sa_if.switch_request[ip]),
						.sa_downstream_vc_o(external_router.dut.ib2sa_if.downstream_vc[ip]),
						.out_port_o(out_port[3 * (ip * 2)+:6]),
						.is_full_o(is_full[ip]),
						.is_empty_o(is_empty[ip]),
						.error_o(error_o[ip * 2+:2])
					);
				end
			end
			assign input_block.rst = rst;
			assign input_block.clk = clk;
			assign input_block.data_i = data_in;
			assign input_block.valid_flit_i = is_valid_in;
			assign is_on_off_out = input_block.on_off_o;
			assign is_allocatable_out = input_block.vc_allocatable_o;
			assign error_o = input_block.error_o;
			if (1) begin : crossbar
				reg _sv2v_0;
				localparam noc_params_PORT_NUM = 5;
				localparam noc_params_MESH_SIZE_X = 5;
				localparam noc_params_DEST_ADDR_SIZE_X = 3;
				localparam noc_params_MESH_SIZE_Y = 5;
				localparam noc_params_DEST_ADDR_SIZE_Y = 3;
				localparam noc_params_HEAD_PAYLOAD_SIZE = 16;
				localparam noc_params_FLIT_DATA_SIZE = 22;
				localparam noc_params_VC_NUM = 2;
				localparam noc_params_VC_SIZE = 1;
				reg [124:0] data_o;
				always @(*) begin
					if (_sv2v_0)
						;
					begin : sv2v_autoblock_1
						reg signed [31:0] ip;
						for (ip = 0; ip < noc_params_PORT_NUM; ip = ip + 1)
							data_o[ip * 25+:25] = external_router.dut.ib2xbar_if.flit[external_router.dut.sa2xbar_if.input_vc_sel[ip]];
					end
				end
				initial _sv2v_0 = 0;
			end
			assign data_out = crossbar.data_o;
			if (1) begin : switch_allocator
				reg _sv2v_0;
				wire rst;
				wire clk;
				localparam noc_params_PORT_NUM = 5;
				localparam noc_params_VC_NUM = 2;
				wire [9:0] on_off_i;
				reg [4:0] valid_flit_o;
				reg [9:0] request_cmd;
				wire [9:0] grant;
				separable_input_first_allocator #(.VC_NUM(noc_params_VC_NUM)) separable_input_first_allocator(
					.rst(rst),
					.clk(clk),
					.request_i(request_cmd),
					.out_port_i(external_router.dut.ib2sa_if.out_port),
					.grant_o(grant)
				);
				localparam noc_params_PORT_SIZE = 3;
				localparam noc_params_VC_SIZE = 1;
				always @(*) begin
					if (_sv2v_0)
						;
					begin : sv2v_autoblock_2
						reg signed [31:0] port;
						for (port = 0; port < noc_params_PORT_NUM; port = port + 1)
							begin
								external_router.dut.ib2sa_if.valid_sel[port] = 1'b0;
								valid_flit_o[port] = 1'b0;
								external_router.dut.ib2sa_if.vc_sel[port] = {noc_params_VC_SIZE {1'b0}};
								external_router.dut.sa2xbar_if.input_vc_sel[port] = {noc_params_PORT_SIZE {1'b0}};
								request_cmd[port * 2+:2] = {noc_params_VC_NUM {1'b0}};
							end
					end
					begin : sv2v_autoblock_3
						reg signed [31:0] up_port;
						for (up_port = 0; up_port < noc_params_PORT_NUM; up_port = up_port + 1)
							begin : sv2v_autoblock_4
								reg signed [31:0] up_vc;
								for (up_vc = 0; up_vc < noc_params_VC_NUM; up_vc = up_vc + 1)
									if (external_router.dut.ib2sa_if.switch_request[up_port][up_vc] & on_off_i[(external_router.dut.ib2sa_if.out_port[((up_port * 2) + up_vc) * 3+:3] * 2) + external_router.dut.ib2sa_if.downstream_vc[up_port][up_vc+:1]])
										request_cmd[(up_port * 2) + up_vc] = 1'b1;
							end
					end
					begin : sv2v_autoblock_5
						reg signed [31:0] up_port;
						for (up_port = 0; up_port < noc_params_PORT_NUM; up_port = up_port + 1)
							begin : sv2v_autoblock_6
								reg signed [31:0] up_vc;
								for (up_vc = 0; up_vc < noc_params_VC_NUM; up_vc = up_vc + 1)
									if (grant[(up_port * 2) + up_vc]) begin
										external_router.dut.ib2sa_if.vc_sel[up_port] = up_vc;
										external_router.dut.ib2sa_if.valid_sel[up_port] = 1'b1;
										valid_flit_o[external_router.dut.ib2sa_if.out_port[((up_port * 2) + up_vc) * 3+:3]] = 1'b1;
										external_router.dut.sa2xbar_if.input_vc_sel[external_router.dut.ib2sa_if.out_port[((up_port * 2) + up_vc) * 3+:3]] = up_port;
									end
							end
					end
				end
				initial _sv2v_0 = 0;
			end
			assign switch_allocator.rst = rst;
			assign switch_allocator.clk = clk;
			assign switch_allocator.on_off_i = is_on_off_in;
			assign is_valid_out = switch_allocator.valid_flit_o;
			if (1) begin : vc_allocator
				reg _sv2v_0;
				wire rst;
				wire clk;
				localparam noc_params_PORT_NUM = 5;
				localparam noc_params_VC_NUM = 2;
				wire [9:0] idle_downstream_vc_i;
				reg [9:0] request_cmd;
				wire [9:0] grant;
				reg [9:0] is_available_vc;
				reg [9:0] is_available_vc_next;
				separable_input_first_allocator #(.VC_NUM(noc_params_VC_NUM)) separable_input_first_allocator(
					.rst(rst),
					.clk(clk),
					.request_i(request_cmd),
					.out_port_i(external_router.dut.ib2va_if.out_port),
					.grant_o(grant)
				);
				always @(posedge clk or posedge rst)
					if (rst)
						is_available_vc <= {10 {1'b1}};
					else
						is_available_vc <= is_available_vc_next;
				localparam noc_params_VC_SIZE = 1;
				function [0:0] assign_downstream_vc;
					input reg [2:0] port;
					reg [0:1] _sv2v_jump;
					begin
						_sv2v_jump = 2'b00;
						assign_downstream_vc = {noc_params_VC_SIZE {1'bx}};
						begin : sv2v_autoblock_7
							reg signed [31:0] vc;
							begin : sv2v_autoblock_8
								reg signed [31:0] _sv2v_value_on_break;
								for (vc = 0; vc < noc_params_VC_NUM; vc = vc + 1)
									if (_sv2v_jump < 2'b10) begin
										_sv2v_jump = 2'b00;
										if (is_available_vc[(port * 2) + vc]) begin
											assign_downstream_vc = vc;
											_sv2v_jump = 2'b10;
										end
										_sv2v_value_on_break = vc;
									end
								if (!(_sv2v_jump < 2'b10))
									vc = _sv2v_value_on_break;
								if (_sv2v_jump != 2'b11)
									_sv2v_jump = 2'b00;
							end
						end
					end
				endfunction
				always @(external_router.dut.vc_allocator.idle_downstream_vc_i or external_router.dut.vc_allocator.is_available_vc or external_router.dut.ib2va_if.out_port or external_router.dut.ib2va_if.vc_new or external_router.dut.ib2va_if.out_port or external_router.dut.vc_allocator.is_available_vc or external_router.dut.vc_allocator.grant or external_router.dut.ib2va_if.out_port or external_router.dut.vc_allocator.is_available_vc or external_router.dut.ib2va_if.vc_request or external_router.dut.vc_allocator.is_available_vc or _sv2v_0) begin
					if (_sv2v_0)
						;
					is_available_vc_next = is_available_vc;
					begin : sv2v_autoblock_9
						reg signed [31:0] up_port;
						for (up_port = 0; up_port < noc_params_PORT_NUM; up_port = up_port + 1)
							begin : sv2v_autoblock_10
								reg signed [31:0] up_vc;
								for (up_vc = 0; up_vc < noc_params_VC_NUM; up_vc = up_vc + 1)
									begin
										request_cmd[(up_port * 2) + up_vc] = 1'b0;
										external_router.dut.ib2va_if.vc_valid[up_port][up_vc] = 1'b0;
										external_router.dut.ib2va_if.vc_new[up_port][up_vc+:1] = {noc_params_VC_SIZE {1'bx}};
									end
							end
					end
					begin : sv2v_autoblock_11
						reg signed [31:0] up_port;
						for (up_port = 0; up_port < noc_params_PORT_NUM; up_port = up_port + 1)
							begin : sv2v_autoblock_12
								reg signed [31:0] up_vc;
								for (up_vc = 0; up_vc < noc_params_VC_NUM; up_vc = up_vc + 1)
									if (external_router.dut.ib2va_if.vc_request[up_port][up_vc] & is_available_vc[external_router.dut.ib2va_if.out_port[((up_port * 2) + up_vc) * 3+:3] * 2+:2])
										request_cmd[(up_port * 2) + up_vc] = 1'b1;
							end
					end
					begin : sv2v_autoblock_13
						reg signed [31:0] up_port;
						for (up_port = 0; up_port < noc_params_PORT_NUM; up_port = up_port + 1)
							begin : sv2v_autoblock_14
								reg signed [31:0] up_vc;
								for (up_vc = 0; up_vc < noc_params_VC_NUM; up_vc = up_vc + 1)
									if (grant[(up_port * 2) + up_vc]) begin
										external_router.dut.ib2va_if.vc_new[up_port][up_vc+:1] = assign_downstream_vc(external_router.dut.ib2va_if.out_port[((up_port * 2) + up_vc) * 3+:3]);
										external_router.dut.ib2va_if.vc_valid[up_port][up_vc] = 1'b1;
										is_available_vc_next[(external_router.dut.ib2va_if.out_port[((up_port * 2) + up_vc) * 3+:3] * 2) + external_router.dut.ib2va_if.vc_new[up_port][up_vc+:1]] = 1'b0;
									end
							end
					end
					begin : sv2v_autoblock_15
						reg signed [31:0] down_port;
						for (down_port = 0; down_port < noc_params_PORT_NUM; down_port = down_port + 1)
							begin : sv2v_autoblock_16
								reg signed [31:0] down_vc;
								for (down_vc = 0; down_vc < noc_params_VC_NUM; down_vc = down_vc + 1)
									if (~is_available_vc[(down_port * 2) + down_vc] & idle_downstream_vc_i[(down_port * 2) + down_vc])
										is_available_vc_next[(down_port * 2) + down_vc] = 1'b1;
							end
					end
				end
				initial _sv2v_0 = 0;
			end
			assign vc_allocator.rst = rst;
			assign vc_allocator.clk = clk;
			assign vc_allocator.idle_downstream_vc_i = is_allocatable_in;
			initial _sv2v_0 = 0;
		end
	endgenerate
	assign dut.clk = clk;
	assign dut.rst = rst;
	assign errors = dut.error_o;
endmodule
